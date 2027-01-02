"""Bring a finished ski map page into this site -> ski/<slug>/ (its page and data) and ski/app/ (code all ski maps share).

The ski maps are made in their own project, which is only read here, never changed. Build the page there first, then:
    python3 tools/import_ski.py <folder with the finished page> [--pdf <address of a PDF the owner made free>]
Do not edit ski/ by hand: change it there, or below, and run this again.

What changes on the way in:
- Addresses that started at the root of its own site now start at /ski/. MapLibre is the site's own copy (the same version).
- Its offline worker looks after /ski/<slug> only, and only clears its own old copies. It never touches the worker in
  sw.js (saved areas of the main map), and that one leaves these pages alone.
- The runs on the resort's own map, and the lifts, also go to data/<area>/ so the main map draws them. Then run
  AREA=<area> python3 tools/build_layers.py, and add the resort to SKI in js/map.js. A resort where the site has no map area yet
  (California, 26 Dec 2026) gets its page and its badge only: js/ski.js says so. Import it again when its area exists; --area names one
  that is still on its way.
- With --store the big files (photo, topo, heights, trees, buildings, ground) do not go into the repository but to workshop/storage-files/,
  from where tools/upload_files.py sends them to the storage (tools/storage.py). The page (data-files) says which version it wants.
  The page, the lists of runs and lifts, and the worker stay here. A map saved on a phone keeps these files under their /ski/<slug>/ address
  either way, so it goes on working when a ski map moves or the storage gets another address.
- The PDF and its buttons are left out unless --pdf says where a free one is. A PDF is never copied into the repository.
Every replacement must be found: if the ski project changes, this stops instead of making a half-moved page.
"""
import argparse
import atexit
import getpass
import hashlib
import json
import math
import os
import re
import shutil
import subprocess
import tempfile
from html import escape, unescape

import areas
import storage

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PRIVATE = re.compile(r"/Users/|awesome[ -]?ski|vercel\.app|\b" + re.escape(getpass.getuser()) + r"\b", re.I)

# Arrows that can be read through goggles on bright snow (the owner's ask, 25 Dec 2026): large, turned to face the reader in 3D
# instead of lying flat on the slope, in the rating's color inside a thick white rim and a black one (yellow: black only), so they stand out by
# brightness and not only by color. The key's samples are drawn the same way.
ARROWS = [("""    return canvas(40, 40, function (g) {
      g.beginPath(); g.moveTo(36, 20); g.lineTo(6, 6); g.lineTo(14, 20); g.lineTo(6, 34); g.closePath();
      g.fillStyle = fill; g.fill(); g.lineWidth = 3; g.lineJoin = 'round'; g.strokeStyle = edge; g.stroke();
    });""", """    return canvas(88, 88, function (g) {
      g.beginPath(); g.moveTo(76, 44); g.lineTo(16, 15); g.lineTo(30, 44); g.lineTo(16, 73); g.closePath(); g.lineJoin = 'round';
      [['#111', 22]].concat(edge === '#111' ? [] : [[edge, 14]]).forEach(function (r) { g.strokeStyle = r[0]; g.lineWidth = r[1]; g.stroke(); });
      g.fillStyle = fill; g.fill();
    });""", 1), ("'symbol-spacing': 110, 'icon-rotation-alignment': 'map'", "'symbol-spacing': 120, 'icon-rotation-alignment': 'map', 'icon-pitch-alignment': 'viewport'", 1)]
ARROWS_3D = [("12, on ? 0.46 : 0.38, 13, on ? 0.56 : 0.44, 16, on ? 0.95 : 0.78", "12, 0.27, 13, 0.38, 14, 0.54, 16, 0.74", 1),
             ("12, on ? 0.55 : 0.45, 13, on ? 0.66 : 0.52, 16, on ? 1.1 : 0.92", "12, 0.24, 13, 0.32, 14, 0.42, 16, 0.6", 1)]
# Lifts must not look like runs (the owner's ask, 25 Dec 2026): no arrows, a plain red line of one width at every zoom, with chairs on it.
# In 3D they hang in the air as straight cables: tools/ski_cable.js. The lift-arrows layer stays, unseen, because the ski page's own code names it.
LIFTS = [("'icon-image': 'arrow-lift',", "visibility: 'none', 'icon-image': 'arrow-lift',", 1),
         ("paint: { 'line-color': '#fff', 'line-width': wide(2.1) }", "paint: { 'line-color': '#fff', 'line-width': 7 }", 1),
         ("paint: { 'line-color': COLOR.lift, 'line-width': wide(1.3) }", "paint: { 'line-color': COLOR.lift, 'line-width': 4 }", 1),
         ("        if (hit) show1(ev.lngLat, hit.source, whole(hit));",
          "        var lift = (!hit || hit.source !== 'places') && explore && explore.cable && explore.cable(p, ev.lngLat);\n"
          "        if (lift) show1(ev.lngLat, 'lifts', lift); else if (hit) show1(ev.lngLat, hit.source, whole(hit));", 1),
         # Run arrows: fewer, the map was too busy. Seen from far away only the longer runs have them.
         ("'symbol-spacing': 120,", "'symbol-spacing': 300,", 1),
         ("'icon-image': ['concat', 'arrow-', ['get', 'color']]", "'icon-image': ['step', ['zoom'], ['case', ['>=', ['coalesce', ['get', 'length_ft'], 0], 1500], ['concat', 'arrow-', ['get', 'color']], ''], 14, ['concat', 'arrow-', ['get', 'color']]]", 1)]
LIFTS_3D = [("['lifts-case', 1.9], ['lifts', 1.15], ", "", 1),
            ("      map.addSource('built',", "      cables = window.SkiCable({ map: map, lifts: o.data.lifts.features, ground: ground, color: W.lift.line, signs: '/ski/app/img/' });\n"
             "      map.addLayer(cables, 'lift-names');\n      map.addSource('built',", 1),
            ("      mark('flat', on ? null : '1');", "      cables.show(on);\n"
             "      ['lifts-case', 'lifts'].forEach(function (l) { map.setPaintProperty(l, 'line-opacity', on ? 0 : 1); });\n"
             "      map.setFilter('lift-signs', on ? ['==', ['get', 'seats'], null] : null);\n      mark('flat', on ? null : '1');", 1),
            ("    return { run: run };", "    return { run: run, cable: function (p, at) { return is3d && cables ? cables.hit(p, at) : null; } };", 1),
            ("hasDem = false, ground = null;", "hasDem = false, ground = null, cables = null;", 1)]
# The big files may be in the storage (js/storage.js): the page then says where, in data-files.
FAR_MAP = [("base = box.dataset.base;", "base = box.dataset.base, files = box.dataset.files ? window.STORAGE + box.dataset.files : base;", 1),
           ("tiles: [location.origin + base + name + '/{z}/{x}/{y}.webp']", "tiles: [new URL(files, location.href).href + name + '/{z}/{x}/{y}.webp']", 1),
           ("return fetch(base + 'data/' + name + '.geojson')", "return fetch((name === 'ground' ? files : base) + 'data/' + name + '.geojson')", 1),
           ("data: data, base: base,", "data: data, base: base, files: files,", 2)]
FAR_3D = [("return heights(o.base, have);", "return heights(o.files, have);", 1), ("trees(o.base, get('trees'), TALL)", "trees(o.files, get('trees'), TALL)", 1),
          ("data: o.base + 'data/buildings.geojson'", "data: o.files + 'data/buildings.geojson'", 1)]
# The first view (and the home button): from below the mountain, but a ridge on the near side of the valley must not stand in front of the lifts (Snowbird, 27 Dec 2026).
# If a lift's end is hidden by ground or off the picture, less tilt and other directions are tried. tools/check_ski_view.js tests every map.
# What a hill hides is worked out from a depth picture. Renewed only on "idle", which never comes while one request hangs (a weak signal), it stayed old and hid every name, badge and sign in 3D
DEPTH = [("""    map.on('move', function () { stale = true; });
    map.on('data', function (e) { if (e.sourceId === 'dem' && e.tile) stale = true; });
    map.on('idle', function () { if (is3d && stale) { stale = false; map.painter.terrainFacilitator.dirty = true; map.triggerRepaint(); } });
""", """    var due = 0;
    function depth() {
      stale = true; if (due) return;
      due = setTimeout(function () { due = 0; if (!is3d || !stale) return; if (map.isMoving()) return depth(); stale = false; map.painter.terrainFacilitator.dirty = true; map.triggerRepaint(); }, 150);
    }
    map.on('move', depth); map.on('terrain', depth);
    map.on('data', function (e) { if (e.sourceId === 'dem' && e.tile) depth(); });
    map.on('idle', function () { if (stale) depth(); });
""", 1)]
HOME_3D = [("      fly({ center: c.center, zoom: is3d ? fit - 0.08 - room[1] : c.zoom, pitch: is3d ? 58 : 0, bearing: turn, duration: calm ? 0 : ms }, (is3d ? 45 : 0) + (innerWidth > 900 ? 35 : 0) - room[0]);",
            "      if (is3d) { var v = clearView({ center: c.center, zoom: fit - 0.08 - room[1], pitch: 58, bearing: turn }, 45 + (innerWidth > 900 ? 35 : 0) - room[0]); fly({ center: v.center, zoom: v.zoom, pitch: v.pitch, bearing: v.bearing, duration: calm ? 0 : ms }, 0); }\n"
            "      else fly({ center: c.center, zoom: c.zoom, pitch: 0, bearing: 0, duration: calm ? 0 : ms }, innerWidth > 900 ? 35 : 0);", 1),
           ("    function home(ms) {", """    // How bad is a view: 8 for each lift end that ground hides or that is off the picture, 4 for one under a button. Worked out with the camera's own numbers, before the map moves.
    var ends = [], all = [], known = {};
    // The buttons that lie over the map, as boxes in the picture
    function buttons() {
      var m = $('map').getBoundingClientRect();
      return [$('over'), $('bar'), document.querySelector('.maplibregl-ctrl-top-right')].filter(Boolean).map(function (e) { var b = e.getBoundingClientRect(); return [b.left - m.left - 6, b.top - m.top - 6, b.right - m.left + 6, b.bottom - m.top + 6]; });
    }
    function sight(v, only, most) {
      var t = map.transform, D = t.cameraToCenterDistance, size = 512 * Math.pow(2, v.zoom), m = maplibregl.MercatorCoordinate.fromLngLat(v.center), up = size * m.meterInMercatorCoordinateUnits(), h0 = ground(v.center);
      var a = v.bearing * Math.PI / 180, s = Math.sin(a), c = Math.cos(a), p = v.pitch * Math.PI / 180, sp = Math.sin(p), cp = Math.cos(p);
      var over = only ? buttons() : [], r = { bad: 0, x0: 1e9, x1: -1e9, y0: 1e9, y1: -1e9 }, eye = [m.x - s * D * sp / size, m.y + c * D * sp / size, h0 + D * cp / up];
      (only || all).forEach(function (q) {
        if (r.bad >= most) return;                                             // already worse than the best one
        var dx = (q.x - m.x) * size, dy = (q.y - m.y) * size, z = (q.h - h0) * up, f = dx * s - dy * c, far = D + f * sp - z * cp;
        var x = t.width / 2 + (dx * c + dy * s) * D / far, y = t.height / 2 - (f * cp + z * sp) * D / far;
        if (far <= 0) { r.bad += 8; return; }
        r.x0 = Math.min(r.x0, x); r.x1 = Math.max(r.x1, x); r.y0 = Math.min(r.y0, y); r.y1 = Math.max(r.y1, y);
        if (!only) return;
        var gone = x < 8 || y < 8 || x > t.width - 8 || y > t.height - 8, h = q.h + 6;
        for (var i = 1; i < 160 && !gone; i++) { var u = i * i / 25600; gone = ground(new maplibregl.MercatorCoordinate(q.x + (eye[0] - q.x) * u, q.y + (eye[1] - q.y) * u, 0).toLngLat()) > h + (eye[2] - h) * u; }
        if (gone) r.bad += 8; else if (over.some(function (b) { return x > b[0] && x < b[2] && y > b[1] && y < b[3]; })) r.bad += 4;
      });
      return r;
    }
    // Move and zoom until the whole ski area is in the picture, clear of the buttons.
    function framed(v) {
      var t = map.transform, bar = $('bar').getBoundingClientRect(), map0 = $('map').getBoundingClientRect(), top = 74, side = 26, low = Math.max(44, map0.bottom - bar.top + 18);
      // The library keeps the picture inside the map's limits: no wider, and no nearer to the edge, than it allows
      var B = map.getMaxBounds(), sw = maplibregl.MercatorCoordinate.fromLngLat(B.getSouthWest()), ne = maplibregl.MercatorCoordinate.fromLngLat(B.getNorthEast());
      var least = Math.max(map.getMinZoom(), Math.log2(t.width / 512 / (ne.x - sw.x)), Math.log2(t.height / 512 / (sw.y - ne.y)));
      function kept(n, a, b, half) { return Math.max(a + half, Math.min(b - half, n)); }
      for (var i = 0; i < 8; i++) {
        var r = sight(v), fit = Math.log2(Math.min((t.width - 2 * side) / Math.max(1, r.x1 - r.x0), Math.max(60, t.height - top - low) / Math.max(1, r.y1 - r.y0)));
        v.zoom = Math.max(least, Math.min(16, v.zoom + Math.max(-0.5, Math.min(0.5, fit))));
        var size = 512 * Math.pow(2, v.zoom), a = v.bearing * Math.PI / 180, x = ((r.x0 + r.x1) / 2 - t.width / 2) / size, y = ((r.y0 + r.y1) / 2 - (top + t.height - low) / 2) / size / Math.cos(v.pitch * Math.PI / 180), m = maplibregl.MercatorCoordinate.fromLngLat(v.center);
        v.center = new maplibregl.MercatorCoordinate(kept(m.x + x * Math.cos(a) - y * Math.sin(a), sw.x, ne.x, t.width / 2 / size), kept(m.y + x * Math.sin(a) + y * Math.cos(a), ne.y, sw.y, t.height / 2 / size), 0).toLngLat();
      }
      return v;
    }
    function clearView(v, up) {
      var key = map.transform.width + 'x' + map.transform.height;
      if (known[key]) return known[key];
      if (!all.length) {
        var spot = function (c) { var m = maplibregl.MercatorCoordinate.fromLngLat([c[0], c[1]]); return { x: m.x, y: m.y, h: ground({ lng: c[0], lat: c[1] }) }; };
        o.data.lifts.features.forEach(function (f) { var c = f.geometry.coordinates; ends.push(spot(c[0]), spot(c[c.length - 1])); });
        all = ends.slice();
        o.data.runs.features.forEach(function (f) { var c = f.geometry.coordinates; if (f.geometry.type === 'LineString') all.push(spot(c[0]), spot(c[c.length >> 1]), spot(c[c.length - 1])); });
      }
      var w = maplibregl.MercatorCoordinate.fromLngLat(v.center), a = v.bearing * Math.PI / 180, d = up / (512 * Math.pow(2, v.zoom)) / Math.cos(v.pitch * Math.PI / 180);
      v.center = new maplibregl.MercatorCoordinate(w.x - Math.sin(a) * d, w.y + Math.cos(a) * d, 0).toLngLat();
      var best = v, cost = sight(v, ends).bad, tries = [], began = performance.now();
      [58, 54, 50, 46, 42, 38, 34, 30].forEach(function (p) { [0, 20, -20, 40, -40, 60, -60, 90, -90, 120, -120, 150, -150, 180].forEach(function (b) { tries.push([(58 - p) * 0.4 + Math.abs(b) * 0.12, p, b]); }); });
      tries.sort(function (x, y) { return x[0] - y[0]; }).some(function (q) {
        if (q[0] >= cost || performance.now() - began > 500) return true;                 // a slow phone takes the best one found so far
        var n = framed({ center: v.center, zoom: v.zoom, pitch: q[1], bearing: v.bearing + q[2] }), much = q[0] + sight(n, ends, cost - q[0]).bad;
        if (much < cost) { cost = much; best = n; }
      });
      return (known[key] = best);
    }
    function home(ms) {""", 1)]
# Saved files keep their address on this site as their name, wherever they came from. The version is the one the list of files (pack.json) names:
# a page the worker kept from an older visit would else save its own old pictures under the new version's mark.
FAR_SAVE = [("return fetch(u, { cache: 'no-store' })", "return fetch(o.files === o.base ? u : u.replace(o.base, o.files.replace(/[^/]+\\/$/, pack.v + '/')), { cache: 'no-store' })", 1),
            # How many files were saved is kept with the mark, so a map with holes is found without signal too
            ("JSON.stringify({ v: pack.v })", "JSON.stringify({ v: pack.v, n: pack.files.length })", 1),
            ("        if (!a[0] || !a[1] || a[0].v !== a[1].v) return a;\n", "        var need = a[0] && (a[0].n || a[1] && a[0].v === a[1].v && a[1].files.length); if (!need) return a;\n", 1),
            ("return caches.open(PRE + a[1].v)", "return caches.open(PRE + a[0].v)", 1),
            (".length < a[1].files.length ? [null, a[1]] : a; });", ".length < need ? [null, a[1], true] : a; });", 1),
            (" : 'You need a signal to save this map.';", " : a[2] ? 'Part of the saved map is gone from this phone. Save it again when you have a signal.' : 'You need a signal to save this map.';", 1)]
BIG = ("ground.geojson", "buildings.geojson", "trees.bin")
# The longest way down: the ski project leaves out dead ends since 28 Dec 2026 (Stratton never finished). Should a mountain still take forever, the search is cut short.
LONGEST = [("      if (busy[u] || !can[u]) return null;", "      if (busy[u] || !can[u] || ++steps > 200000) return null;", 1),
           ("    var back = {}, can = {}, line = [];", "    var steps = 0, back = {}, can = {}, line = [];", 1),
           ('    if (!top) return null;\n    var path = [', '    if (!top || steps > 200000) return null;                          // the search was cut short: better none than a wrong one\n    var path = [', 1)]
# The USDA snow station at each resort and its clock (hours from UTC): js/snow.js shows its reading under the buttons.
# Left out: Cascade Summit (388:OR:SNTL) for Willamette Pass. On 1 January 2027 its depth jumped between 25 and 120 in from hour to hour
SNOTEL = {"donner-ski-ranch": ("428:CA:SNTL", -8, "CSS Lab, 6,890 ft, 2 miles west"),
          "lee-canyon": ("1112:NV:SNTL", -8, "Lee Canyon, 8,620 ft"),
          "teton-pass-montana": ("649:MT:SNTL", -8, "Mount Lockhart, 6,430 ft, a mile southwest"),
          "bluewood": ("824:WA:SNTL", -8, "Touchet, 5,520 ft, 3 miles north"),
          "showdown": ("437:MT:SNTL", -8, "Deadman Creek, 6,440 ft, 3 miles south"),
          "boreal": ("428:CA:SNTL", -8, "CSS Lab, 6,890 ft, a mile southwest"),
          "soda-springs": ("428:CA:SNTL", -8, "CSS Lab, 6,890 ft, a mile east"),
          "mt-spokane": ("707:WA:SNTL", -8, "Quartz Peak, 4,710 ft, 3 miles south"),
          "monarch": ("701:CO:SNTL", -8, "Porphyry Creek, 10,790 ft, 2 miles south"),
          "pebble-creek": ("1299:ID:SNTL", -8, "Pebble Creek, 6,520 ft, 3 miles east"),
          "lookout-pass": ("594:ID:SNTL", -8, "Lookout, 5,180 ft"),
          "blacktail-mountain": ("1144:MT:SNTL", -8, "Blacktail Mtn, 5,660 ft, 3 miles south"),
          "mt-hood-skibowl": ("655:OR:SNTL", -8, "Mud Ridge, 4,070 ft, 3 miles southeast"),
          "beaver-mountain": ("1115:UT:SNTL", -8, "Klondike Narrows, 7,280 ft, 3 miles west"),
          "hoodoo": ("526:OR:SNTL", -8, "Hogg Pass, 4,800 ft, a mile northeast"),
          "arizona-snowbowl": ("927:AZ:SNTL", -8, "Snowslide Canyon, 9,720 ft, 3 miles east"),
          "sundance": ("820:UT:SNTL", -8, "Timpanogos Divide, 8,180 ft, 4 miles north"),
          "homewood": ("848:CA:SNTL", -8, "Ward Creek #3, 6,750 ft, 5 miles northwest"),
          "mt-rose": ("652:NV:SNTL", -8, "Mt Rose Ski Area, 8,810 ft"),
          "solitude": ("366:UT:SNTL", -8, "Brighton, 8,790 ft, a mile southeast"),
          "brighton": ("366:UT:SNTL", -8, "Brighton, 8,790 ft"),
          "stevens-pass": ("791:WA:SNTL", -8, "Stevens Pass, 3,940 ft"),
          "sunrise-park": ("310:AZ:SNTL", -8, "Baldy, 9,210 ft, 4 miles northeast"),
          "timberline": ("651:OR:SNTL", -8, "Mt Hood Test Site, 5,380 ft, less than a mile south of the lodge"), "white-pass": ("692:WA:SNTL", -8, "Pigtail Peak, 5,800 ft"),
          "taos": ("1168:NM:SNTL", -8, "Taos Powderhorn, 11,020 ft"),
          "hogadon": ("389:WY:SNTL", -8, "Casper Mountain, 7,940 ft, 1.4 miles away"), "white-pine": ("468:WY:SNTL", -8, "Elkhart Park, 9,410 ft, 2 miles north"),
          "snowy-range": ("367:WY:SNTL", -8, "Brooklyn Lake, 10,250 ft, 3 miles northwest"),
          "bogus-basin": ("978:ID:SNTL", -8, ""), "brundage": ("370:ID:SNTL", -8, "Brundage Reservoir, 3 miles north"),
          "lost-trail": ("727:MT:SNTL", -8, "Saddle Mountain, half a mile away"), "little-ski-hill": ("319:ID:SNTL", -8, "Bear Basin, 2 miles away"),
          "soldier-mountain": ("769:ID:SNTL", -8, "Soldier Ranger Station, at the foot of the mountain"), "montana-snowbowl": ("901:MT:SNTL", -8, "Stuart Mountain, 4 miles away, near the height of the top"),
          "discovery": ("850:MT:SNTL", -8, "Warm Springs, 4 miles away, near the height of the top"),
          "powder-mountain": ("1300:UT:SNTL", -8, ""), "park-city": ("814:UT:SNTL", -8, "Thaynes Canyon, 9,260 ft"),
          "deer-valley": ("814:UT:SNTL", -8, "Thaynes Canyon, 9,260 ft, 3 miles west"), "palisades-tahoe": ("784:CA:SNTL", -8, "8,010 ft"),
          "big-sky": ("590:MT:SNTL", -8, "Lone Mountain, 8,820 ft"), "heavenly": ("518:CA:SNTL", -8, "Heavenly Valley, 8,540 ft"),
          "schweitzer": ("738:ID:SNTL", -8, "Schweitzer Basin, 6,090 ft"),
          "vail": ("842:CO:SNTL", -8, "Vail Mountain, 10,290 ft"), "steamboat": ("457:CO:SNTL", -8, "Dry Lake, 8,240 ft, 4 miles north"),
          "winter-park": ("335:CO:SNTL", -8, "Berthoud Summit, 11,300 ft, 3 miles south"),
          "breckenridge": ("415:CO:SNTL", -8, "Copper Mountain, 10,500 ft, 3 miles west"),
          "copper-mountain": ("415:CO:SNTL", -8, "Copper Mountain, 10,500 ft"), "beaver-creek": ("1040:CO:SNTL", -8, "McCoy Park, 9,500 ft"),
          "telluride": ("1344:CO:SNTL", -8, "Alta Lakes, 11,290 ft"), "loveland": ("602:CO:SNTL", -8, "Loveland Basin, 11,410 ft"),
          "red-lodge": ("407:MT:SNTL", -8, "Cole Creek, 7,910 ft"),
          "wolf-creek": ("874:CO:SNTL", -8, "Wolf Creek Summit, 10,930 ft"), "crested-butte": ("380:CO:SNTL", -8, "Butte, 10,190 ft"),
          "arapahoe-basin": ("505:CO:SNTL", -8, "Grizzly Peak, 11,110 ft, 1 mile north"),
          "snowbird": ("766:UT:SNTL", -8, "Snowbird, 9,170 ft"),
          "alta": ("1308:UT:SNTL", -8, "Atwater, 8,750 ft, 1 mile north-west"),
          "grand-targhee": ("1082:WY:SNTL", -8, "Grand Targhee, 9,260 ft"), "crystal-mountain": ("642:WA:SNTL", -8, "Morse Lake, 5,400 ft, 2 miles south"),
          "kirkwood": ("1067:CA:SNTL", -8, "Carson Pass, 8,360 ft, 4 miles north-east"),
          "mt-hood-meadows": ("651:OR:SNTL", -8, "Mt Hood Test Site, 5,380 ft, 3 miles south-west"), "bridger-bowl": ("929:MT:SNTL", -8, "Sacajawea, 6,610 ft, 4 miles north"),
          "sierra-at-tahoe": ("463:CA:SNTL", -8, "Echo Peak, 7,650 ft, 4 miles north"), "mission-ridge": ("507:WA:SNTL", -8, "Grouse Camp, 5,390 ft, 4 miles west"),
          "summit-at-snoqualmie": ("672:WA:SNTL", -8, "Olallie Meadows, 4,010 ft, 3 miles south"), "sugar-bowl": ("428:CA:SNTL", -8, "Css Lab, 6,890 ft, 2.5 miles north-west"),
          "ski-apache": ("1034:NM:SNTL", -8, "Sierra Blanca, 10,250 ft, 1 mile north"), "pajarito": ("708:NM:SNTL", -8, "Quemazon, 9,500 ft, 2 miles north"),
          "eldora": ("564:CO:SNTL", -8, "Lake Eldora, 9,700 ft"), "ski-santa-fe": ("922:NM:SNTL", -8, "Santa Fe, 11,480 ft, 1 mile south"),
          "brian-head": ("1154:UT:SNTL", -8, "Brian Head, 10,040 ft, 1 mile south-west"), "silverton": ("713:CO:SNTL", -8, "Red Mountain Pass, 11,060 ft, 3 miles west")}     # station, its clock, where if not at the resort
# Summits OpenStreetMap has at a wrong height: feet, the highest ground within 50 m of the mark in USGS 3DEP (looked up 26 Dec 2026)
PEAKS = {"silver-mountain": {"Wardner Peak": 6208}, "red-lodge": {"Grizzly Peak": 9417}, "telluride": {"Turkey Creek Mesa": 10816}, "snowbird": {"Red Stack": 11390, "Hidden Peak": 10966, "Mount Baldy": 11070}, "alta": {"Mount Baldy": 11070, "Point Supreme": 10586}, "jackson-hole": {"Apres Vous Peak": 8430}, "winter-park": {"Twin Cones": 12062}}
# Summits on OpenStreetMap that neither the USGS names list nor the resort has at that spot
NO_PEAKS = {"jackson-hole": ["Apres Vous Mountain"]}
# Run names spelled as on the resort's own map or pages
NAMES = {"alta": {"Collin's Face": "Collins Face"}, "jackson-hole": {"Dicks Ditch": "Dick's Ditch", "Rawlin's Bowl": "Rawlins Bowl"}}
# Places the finished page gives restrooms, but where neither OpenStreetMap nor the resort's own pages mark any
NO_RESTROOMS = {"snowbird": ["Mid Gad Restaurant"], "sierra-at-tahoe": ["Smokehouse"]}
# Places whose only sign was a restroom that no source marks: left out
NO_PLACES = {"bridger-bowl": ["Snowflake Hut"]}
# "Open today" on the finished page goes to the resort's front page; this is its report (opened in a browser on 27 December 2026)
REPORTS = {"crystal-mountain": ("https://www.crystalmountainresort.com/", "https://www.crystalmountainresort.com/the-mountain/mountain-report-and-webcams"),
           "mt-hood-meadows": ("https://www.skihood.com/the-mountain/conditions-report", "https://www.skihood.com/mountain-report")}
LIFTS_KEY = [('<path class="arr lift" d="M36 8 25 3l3 5-3 5z"/></svg>Lift, arrow points up', '</svg>Lift: goes up from B to T', 1),
             ('<script src="/js/explore.js" defer></script>', '<script src="/js/cable.js" defer></script>\n<script src="/js/explore.js" defer></script>', 1)]
# Along each chairlift, again and again: a chair with as many riders on it as it carries (the owner's ask). js/map.js draws the same one.
CHAIRS = [("map.addImage(k, canvas(48, 48, function (g) { g.drawImage(icons[k], 0, 0, 48, 48); }), { pixelRatio: 2 });",
           "var w = icons[k].naturalWidth || 48, h = icons[k].naturalHeight || 48, z = h === 48 ? 1 : 2;\n"
           "        map.addImage(k, canvas(w * z, h * z, function (g) { g.drawImage(icons[k], 0, 0, w * z, h * z); }), { pixelRatio: 2 });", 1),
          ("layout: { 'symbol-placement': 'line-center', 'icon-image': ['step'", "layout: { 'symbol-placement': 'line', 'symbol-spacing': 130, 'icon-padding': 0, 'icon-image': ['step'", 1),
          ("'icon-size': ['interpolate', ['linear'], ['zoom'], 12.5, 0.7, 16, 1.1], 'icon-allow-overlap'", "'icon-size': ['interpolate', ['linear'], ['zoom'], 11.5, 0.36, 12.5, 0.48, 14, 0.7, 16, 0.95], 'icon-allow-overlap'", 1)]

# MapLibre points an arrow on a line away from the line's point before it. In 3D it asks the ground's height for that point, and gets 0 when the
# point lies on or past the edge of a map tile: far below the hill, so the arrow points straight up the screen (the owner's find at Chipmunk Hill,
# 26 Dec 2026). So every arrow gets a short line of its own that never touches a tile's edge: the source stops at zoom 14 (EDGE), whose edges are
# also those of every wider zoom, and an arrow near one moves a little along the run. One in the middle of a run, then more with every zoom.
ARROW_LINES = [("      map.addLayer({ id: 'run-arrows', type: 'symbol', source: 'runs', minzoom: 13, filter: ['==', ['get', 'arrow'], true],\n", """      map.addSource('arrows', Object.assign(src({ type: 'FeatureCollection', features: arrowLines(data.runs.features) }), { maxzoom: EDGE }));
      map.addLayer({ id: 'run-arrows', type: 'symbol', source: 'arrows', minzoom: 13, filter: ['>=', ['zoom'], ['get', 'z']],
""", 1), ("'icon-size': ['interpolate', ['linear'], ['zoom'], 13, 0.55, 16, 0.95] }, arrows) });",
          "'icon-size': ['interpolate', ['linear'], ['zoom'], 13, 0.55, 16, 0.95] }, arrows, { 'symbol-placement': 'line-center' }) });", 1),
         ("  function arrow(fill, edge) {\n", """  var EDGE = 14;
  function tileOf(c) {                               // the map tile a spot is in
    var n = Math.pow(2, EDGE), s = Math.sin(c[1] * Math.PI / 180);
    return Math.floor((c[0] + 180) / 360 * n) + '/' + Math.floor((0.5 - Math.log((1 + s) / (1 - s)) / (4 * Math.PI)) * n);
  }
  function arrowLines(runs) {
    var out = [], M = window.SkiRoute.metres;
    runs.forEach(function (f) {
      if (f.properties.arrow !== true) return;
      var c = f.geometry.coordinates, d = [0], i;
      for (i = 1; i < c.length; i++) d.push(d[i - 1] + M(c[i - 1], c[i]));
      var all = d[d.length - 1], px = 78271.5 * Math.cos(c[0][1] * Math.PI / 180), seen = {}, z, k, gap;
      function at(m) {                               // the spot so many metres down the run
        m = Math.max(0, Math.min(all, m));
        for (var j = 1; j < c.length - 1 && d[j] < m; j++);
        var u = d[j] > d[j - 1] ? (m - d[j - 1]) / (d[j] - d[j - 1]) : 0;
        return [c[j - 1][0] + (c[j][0] - c[j - 1][0]) * u, c[j - 1][1] + (c[j][1] - c[j - 1][1]) * u];
      }
      function put(m) {
        var key = Math.round(m); if (seen[key]) return; seen[key] = 1;
        for (var n = 0; n < 17; n++) {               // where it belongs, or up to 40 m along when a tile ends there
          var q = m + (n % 2 ? 5 : -5) * Math.ceil(n / 2), p = at(q), a = at(q - 6), b = at(q + 6), w = M(a, b), x = (b[0] - a[0]) / w * 10, y = (b[1] - a[1]) / w * 10;
          if (q < 0 || q > all || w < 1) continue;        // the way the run goes there, drawn 10 m to both sides
          if (tileOf([p[0] - x * 1.1, p[1] - y * 1.1]) === tileOf([p[0] + x * 1.1, p[1] + y * 1.1])) break;
        }
        if (n < 17) out.push({ type: 'Feature', properties: { color: f.properties.color, length_ft: f.properties.length_ft, z: z }, geometry: { type: 'LineString', coordinates: [[p[0] - x, p[1] - y], [p[0] + x, p[1] + y]] } });
      }
      for (z = 11; z <= 18; z++) {
        gap = 250 * px / Math.pow(2, z);             // 250 pixels apart at this zoom; half as far at the next, so none ever moves
        if (all < gap / 10) continue;                // too short to see an arrow on
        put(all / 2);
        for (k = 1; k * gap < all / 2 - gap * 0.15; k++) { put(all / 2 - k * gap); put(all / 2 + k * gap); }
      }
    });
    return out;
  }
  function arrow(fill, edge) {
""", 1)]


# Signs, letters, names and arrows kept clear of each other at every zoom (asked for 27 Dec 2026 after a look at phones: Killington from far, Wolf Creek
# and Crested Butte close by). MapLibre gives room to the last layer first: places, summits, lift ends, lift names, run names, run arrows. So the lift ends are
# pictures now, not circles, which know nothing of other labels. The chairs in the air keep clear of all of these by themselves: tools/ski_cable.js.
LABELS = [("""      map.addLayer({ id: 'ends', type: 'circle', source: 'ends', minzoom: 13,
        paint: { 'circle-radius': 8, 'circle-color': ['match', ['get', 'end'], 'B', '#fff', COLOR.lift], 'circle-stroke-width': 2, 'circle-stroke-color': ['match', ['get', 'end'], 'B', COLOR.lift, '#fff'],
          'circle-opacity': ['step', ['zoom'], ['case', ['get', 'chair'], 1, 0], 15.5, 1], 'circle-stroke-opacity': ['step', ['zoom'], ['case', ['get', 'chair'], 1, 0], 15.5, 1] } });
      map.addLayer({ id: 'end-names', type: 'symbol', source: 'ends', minzoom: 13,
        layout: { 'text-field': ['step', ['zoom'], ['case', ['get', 'chair'], ['get', 'end'], ''], 15.5, ['get', 'end']], 'text-font': FONT, 'text-size': 11, 'text-allow-overlap': true, 'text-ignore-placement': true },
        paint: { 'text-color': ['match', ['get', 'end'], 'B', COLOR.lift, '#fff'] } });
""", """      ['B', 'T'].forEach(function (k) {
        map.addImage('end-' + k, canvas(40, 40, function (g) {
          g.beginPath(); g.arc(20, 20, 17, 0, 7); g.fillStyle = k === 'B' ? '#fff' : COLOR.lift; g.fill(); g.lineWidth = 4; g.strokeStyle = k === 'B' ? COLOR.lift : '#fff'; g.stroke();
          g.fillStyle = k === 'B' ? COLOR.lift : '#fff'; g.font = '600 22px system-ui, sans-serif'; g.textAlign = 'center'; g.fillText(k, 20, 28);
        }), { pixelRatio: 2 });
      });
      map.addLayer({ id: 'ends', type: 'symbol', source: 'ends', minzoom: 13,
        layout: { 'icon-image': ['step', ['zoom'], ['case', ['get', 'chair'], ['concat', 'end-', ['get', 'end']], ''], 15.5, ['concat', 'end-', ['get', 'end']]], 'icon-allow-overlap': ['step', ['zoom'], false, 16.5, true] } });
""", 1),
          ("'icon-allow-overlap': ['step', ['zoom'], false, 13.5, true] } });", "'icon-allow-overlap': false } });", 1),
          ("'symbol-placement': 'line', 'symbol-spacing': 130, 'icon-padding': 0,", "'symbol-placement': 'line', 'symbol-spacing': 220,", 1),
          ("arrows, { 'symbol-placement': 'line-center' }) });", "arrows, { 'symbol-placement': 'line-center', 'icon-allow-overlap': false, 'icon-ignore-placement': false, 'symbol-sort-key': ['+', ['get', 'z'], ['*', 50, ['get', 'spare']]], 'icon-padding': ['match', ['get', 'spare'], 1, ['literal', [20]], ['literal', [2]]] }) });", 1),
          # An arrow with a name in its place gives way. So each has two spare ones, a little up and down the run, that show only where there is room.
          ("filter: ['>=', ['zoom'], ['get', 'z']],", "filter: ['all', ['>=', ['zoom'], ['get', 'z']], ['<', ['zoom'], ['get', 'end']]],", 1),
          ("      function put(m) {\n        var key = Math.round(m); if (seen[key]) return; seen[key] = 1;", "      function put(m, spare) {\n        var key = Math.round(m); if (seen[key] && !spare) return; if (!spare) seen[key] = 1;", 1),
          ("length_ft: f.properties.length_ft, z: z }", "length_ft: f.properties.length_ft, z: z, spare: spare ? 1 : 0, end: spare ? z + 1 : 99 }", 1),
          ("        put(all / 2);\n        for (k = 1; k * gap < all / 2 - gap * 0.15; k++) { put(all / 2 - k * gap); put(all / 2 + k * gap); }",
           "        for (k = 0; k * gap < all / 2 - (k ? gap * 0.15 : 0); k++) (k ? [-k, k] : [0]).forEach(function (n) {\n          put(all / 2 + n * gap);\n"
           "          [-0.17, 0.17, -0.34, 0.34].forEach(function (u) { var m = all / 2 + (n + u) * gap; if (m > gap * 0.06 && m < all - gap * 0.06) put(m, true); });\n        });", 1),
          # A name on a line broke in two where the line crossed the edge of a map tile (the same fault as with the arrows): its own source has tiles so large that this is rare.
          ("      map.addLayer({ id: 'run-names', type: 'symbol', source: 'runs',", "      ['runs', 'lifts'].forEach(function (k) { map.addSource(k + '-text', Object.assign(src(data[k]), { maxzoom: 11 })); });\n"
           "      map.addLayer({ id: 'run-names', type: 'symbol', source: 'runs-text',", 1),
          ("id: 'lift-names', type: 'symbol', source: 'lifts',", "id: 'lift-names', type: 'symbol', source: 'lifts-text',", 1)]
LABELS_3D = [("'lift-signs', 'ends', 'end-names']", "'lift-signs', 'ends']", 1),
             ("'text-halo-color': '#fff', 'text-halo-width': 2 } });\n    }).catch", "'text-halo-color': '#fff', 'text-halo-width': 2 } }, 'places');\n    }).catch", 1)]
# On a phone a whole first run shows in the list, above the bar (the same look, 27 Dec 2026). Everything to tap stays 44 px high.
LIST_ROOM = (".x3d #list{padding-top:8px}@media(max-width:900px){.x3d #list>label{margin:0;line-height:44px}.x3d #list #q{min-height:44px;margin:0}"
             "#lists .two{margin:6px 0}#lists .two .btn{min-height:44px;padding:4px 10px}#lists .tabs{margin:6px 0}#pane-runs .cap{margin:4px 0;line-height:1.2}#pane-runs #steeps+.cap{display:none}"
             "#steeps button{padding:5px 2px;gap:2px;min-height:44px}#steeps .sl{height:9px}#chips{flex-wrap:nowrap;overflow-x:auto;margin:6px -16px 4px 0;padding-right:16px}#chips .chip{flex:none;padding:0 10px}"
             "#pane-runs .sorter select{min-height:44px;padding:2px 8px}#pane-runs .rows{margin:2px 0}}\n")


# A pair without a way: the map does not know one, which does not say there is none on the mountain (28 Dec 2026)
NO_WAY = [("'This map shows no marked way between these. Ask a lift operator or ski patrol.'",
           "'This map has no marked way between these. There may still be one on the mountain: ask a lift operator or ski patrol.'"),
          ("'No other way was found. Put back something you left out, or ask a lift operator.'",
           "'This map has no other way. Put back something you left out, or ask a lift operator.'")]


# Joins between runs that the map data leaves apart, each checked by hand on the photo (data/ski_joins.json, 28 Dec 2026). Directions word them as a walk, "not a marked run".
# They never count for the longest run or the biggest drop.
JOIN_WORDS = ("if (x.m > 40) t.appendChild(el('small', 'not a marked run", "if (x.m > 40 || x.join) t.appendChild(el('small', 'not a marked run")      # a join is no marked run, however short
JOINS = [("link(a, b, e) { edges[a].push({ to: b, m: e.m, cost: e.cost, kind: e.kind, f: e.f });", "link(a, b, e) { edges[a].push({ to: b, m: e.m, cost: e.cost, kind: e.kind, f: e.f, line: e.line });", 1),
         ("    lifts.forEach(function (a) {\n      lifts.forEach(function (b) {\n        [a.top, a.bottom]", """    // Open ground between two runs, checked on the photo by hand: tools/import_ski.py, joins()
    function spot(name, c, end) {
      var hit = null, d = 15;
      function see(i) { var m = metres(c, nodes[i]); if (m <= d) { d = m; hit = i; } }
      if (end) lifts.forEach(function (L) { if (L.f.properties.name === name) see(L[end]); });
      else runs.forEach(function (r) { if (r.f.properties.name === name) r.ids.forEach(see); });
      return hit;
    }
    (data.runs.joins || []).forEach(function (j) {
      var a = spot(j.from, j.line[0], j.from_lift && 'top'), b = spot(j.to, j.line[j.line.length - 1], j.to_lift && 'bottom'), m, way;
      if (a === null || b === null || a === b || nodes[b][2] > nodes[a][2]) return;             // never up a hill
      way = [nodes[a]].concat(j.line, [nodes[b]]); m = lengthOf(way);   // the line that was checked, whole, and the few steps along the runs to it
      link(a, b, { m: m, cost: m / 0.8, kind: 'walk', line: way });
    });
    lifts.forEach(function (a) {
      lifts.forEach(function (b) {
        [a.top, a.bottom]""", 1),
         ("        if (e.f && avoid && avoid[keyOf(e.f)]) return;", "        if (avoid && (e.f ? avoid[keyOf(e.f)] : e.line && avoid.joins)) return;", 1),
         ("x.e.kind === 'lift' ? liftLine(x.e.f, a) : [b]);", "x.e.kind === 'lift' ? liftLine(x.e.f, a) : x.e.line ? x.e.line.slice(1) : [b]);\n      last.join = last.join || !!x.e.line;", 1),
         ("        if (e.kind === 'walk') { if (ends[e.to])", "        if (e.line) return;\n        if (e.kind === 'walk') { if (ends[e.to])", 1),
         ("      net.edges[u].forEach(function (e) {\n        if (e.kind === 'lift') return;", "      net.edges[u].forEach(function (e) {\n        if (e.kind === 'lift' || e.line) return;", 1),
         ("if (e.kind !== 'walk' || e.m > 90 ||", "if (e.kind !== 'walk' || e.line || e.m > 90 ||", 1),
         ("        var shut = {}; net.lifts", "        var shut = { joins: true }; net.lifts", 1)]


def joins(slug):
    """The joins of data/ski_joins.json for this map, into its list of runs, where route.js reads them. Stops when an end is no longer on its run: look at the photo again."""
    path = os.path.join(ROOT, "ski", slug, "data", "runs.geojson")
    runs = json.loads(read(path))
    lifts = json.loads(read(ROOT, "ski", slug, "data", "lifts.geojson"))["features"]
    mine = [j for j in json.loads(read(ROOT, "data", "ski_joins.json"))["joins"] if j["map"] == slug]
    old = runs.pop("joins", None)

    def off(name, c, lift):
        far = 1e9
        for f in (lifts if lift else runs["features"]):
            q, g = f["properties"], f["geometry"]["coordinates"]
            if q.get("name") != name or not (lift or q["on_resort_map"] and q["color"] in ("green", "blue", "black", "expert")):
                continue
            k = math.cos(math.radians(c[1]))
            at = [((x[0] - c[0]) * 111195 * k, (x[1] - c[1]) * 111195) for x in g]
            if lift:
                far = min(far, math.hypot(*at[-1 if lift == "top" else 0]))
                continue
            for a, b in zip(at, at[1:]):
                dx, dy = b[0] - a[0], b[1] - a[1]
                t = max(0, min(1, -(a[0] * dx + a[1] * dy) / ((dx * dx + dy * dy) or 1)))
                far = min(far, math.hypot(a[0] + t * dx, a[1] + t * dy))
        return far
    for j in mine:
        for name, c, lift in ((j["from"], j["line"][0], j.get("from_lift") and "top"), (j["to"], j["line"][-1], j.get("to_lift") and "bottom")):
            if off(name, c, lift) > 5:
                raise SystemExit(f"{slug}: the join {j['from']} to {j['to']} no longer meets {name}: check data/ski_joins.json against the photo")
    if mine:
        runs["joins"] = [{k: j[k] for k in ("from", "to", "from_lift", "to_lift", "line") if k in j} for j in mine]
    if mine or old:
        write(json.dumps(runs, ensure_ascii=False, separators=(",", ":")), path)


# A height file that sends nothing for 32 seconds (never less than the 25 of worker(), which then gives the saved copy) is asked for once more; then the page says that 3D could not load, and the flat map stays usable (the coordinator's decision, 28 Dec 2026).
# The clock starts again with every piece that arrives, so a slow signal still gets its 3D view.
HEIGHT_WAIT = [("""  /* ---------- ground heights.""", """  /* ---------- a file, or an error when nothing comes for 32 seconds, twice */
  var QUIET = 32000;          // longer than the 25 seconds after which the page's worker (ski/<slug>-sw.js) hands over the saved copy, or a saved map would lose its 3D view
  function patient(url, again) {
    var stop = window.AbortController ? new AbortController() : null, clock, late;
    var over = new Promise(function (ok, no) { late = function () { no(new Error('no answer: ' + url)); if (stop) stop.abort(); }; });
    function tick() { clearTimeout(clock); clock = setTimeout(late, QUIET); }
    tick();
    var all = fetch(url, stop ? { signal: stop.signal } : {}).then(function (r) {
      if (!r.ok) throw new Error(url + ' ' + r.status);
      tick();
      if (!r.body || !r.body.getReader) return r.arrayBuffer();
      var from = r.body.getReader(), got = [], size = 0;
      return from.read().then(function next(x) {
        if (x.done) { var out = new Uint8Array(size), n = 0; got.forEach(function (g) { out.set(g, n); n += g.length; }); return out.buffer; }
        tick(); got.push(x.value); size += x.value.length; return from.read().then(next);
      });
    });
    return Promise.race([all, over]).then(function (b) { clearTimeout(clock); return b; }, function (e) { clearTimeout(clock); if (again) throw e; return patient(url, true); });
  }
  /* ---------- ground heights.""", 1),
  ("fetch(base + 'dem/' + key + '.webp').then(function (r) { if (!r.ok) throw new Error('height ' + r.status); return r.blob(); }).then(function (b) { return createImageBitmap(b,", "patient(base + 'dem/' + key + '.webp').then(function (b) { return createImageBitmap(new Blob([b], { type: 'image/webp' }),", 1),
  ("return fetch(base + 'dem/' + a.join('/') + '.webp').then(function (r) { if (!r.ok) throw new Error('height ' + r.status); return r.arrayBuffer(); }).then(", "return patient(base + 'dem/' + a.join('/') + '.webp').then(", 1),
  ("get('dem').then(function (have) {", "patient(o.base + 'data/dem.geojson').then(function (b) { return JSON.parse(new TextDecoder().decode(b)); }).then(function (have) {", 1)]


# A height piece that fails after the 3D view has started (28 Dec 2026): the ground there looks flatter than it is, so the visitor is told, at once or when 3D is switched on.
HEIGHT_LOST = [("  function heights(base, have) {", "  function heights(base, have, lost) {", 1),
  ("    maplibregl.addProtocol('dem', function (q) {\n", "    maplibregl.addProtocol('dem', function (q) { return piece(q).catch(function (e) { lost(); throw e; }); });\n    function piece(q) {\n", 1),
  ("      }).then(function (b) { return { data: b }; });\n    });\n    return ready;", "      }).then(function (b) { return { data: b }; });\n    }\n    return ready;", 1),
  ("return heights(o.files, have); })", "return heights(o.files, have, less); })", 1),
  ("      mark('flat', on ? null : '1');\n", "      if (on && holes) less();\n      mark('flat', on ? null : '1');\n", 1),
  ("    patient(o.base + 'data/dem.geojson')", """    // A piece of the ground is missing: hills there look flatter than they are
    function less() {
      holes = true; if (!is3d || Date.now() - told < 20000) return;
      told = Date.now(); o.toast('Part of the 3D ground did not load. Slopes there may be steeper than they look. Check your signal and reload the page.', true);
      var box = $('toast'), words = box.textContent; setTimeout(function () { if (box.textContent === words) box.hidden = true; }, 15000);
    }
    patient(o.base + 'data/dem.geojson')""", 1),
  ("hasDem = false, ground = null,", "hasDem = false, ground = null, holes = false, told = 0,", 1)]


# The heights are slow: after 10 seconds the page says that it still waits, until 3D stands or is given up. Never over another message, and not for a visitor who chose the flat map.
HEIGHT_SLOW = [("    patient(o.base + 'data/dem.geojson')", """    var SLOW = 'The 3D view is still loading. The flat map works meanwhile.', given = false;
    function slow() {
      if (hasDem || given || marked('flat')) return;
      if ($('toast').hidden) o.toast(SLOW, true);
      setTimeout(slow, 2000);
    }
    setTimeout(slow, 10000);
    patient(o.base + 'data/dem.geojson')""", 1),
  ("      hasDem = true;\n", "      hasDem = true; if ($('toast').textContent === SLOW) $('toast').hidden = true;\n", 1),
  (".catch(function (e) { console.error(e); o.toast('The 3D view could not load.", ".catch(function (e) { given = true; console.error(e); o.toast('The 3D view could not load.", 1)]


def height_wait(js):
    """explore.js of the ski pages with HEIGHT_WAIT, HEIGHT_LOST and HEIGHT_SLOW in it; what it has already stays as it is."""
    js = js if "function patient(" in js else swap(js, *HEIGHT_WAIT)
    if "var QUIET = 20000;" in js:
        js = swap(js, ("var QUIET = 20000;", HEIGHT_WAIT[0][1].split("  var ")[1].split("\n")[0].join(["var ", ""]), 1), ("nothing comes for 20 seconds", "nothing comes for 32 seconds", 1))
    js = js if "function less(" in js else swap(js, *HEIGHT_LOST)
    return js if "function slow(" in js else swap(js, *HEIGHT_SLOW)


def on_list(text):
    """Most dashed runs were compared with the resort's list of runs, not with its drawn map: say so (28 Dec 2026)."""
    return re.sub(r"([Nn]ot on the resort(?:'|’|&#x27;)s )(?:page or )?map\b", r"\1list", text)


def labels(app):
    """LABELS and LIST_ROOM in the shared code of the ski pages; code that has them already stays as it is."""
    path = os.path.join(app, "js", "map.js")
    if "'end-' + k" not in read(path):
        write(swap(read(path), *LABELS), path)
        path = os.path.join(app, "js", "explore.js")
        write(swap(read(path), *LABELS_3D), path)
    for n in ("map.js", "explore.js"):
        path = os.path.join(app, "js", n)
        write(on_list(height_wait(read(path)) if n == "explore.js" else read(path)), path)
    path = os.path.join(app, "js", "route.js")
    if "data.runs.joins" not in read(path):
        text = read(path)                          # one line is only in the newer code: longestDown() with its list of points that lead to a lift
        write(swap(text, *(j for j in JOINS if "if (ends[e.to])" not in j[0] or j[0] in text)), path)
    text = read(path)
    if OFF_LIFT[1] not in text:
        write(swap(text, (*OFF_LIFT, 1)), path)
    path = os.path.join(app, "js", "extras.js")
    text = read(path)
    write(swap(text, *((old, new, 0 if new in text else 1) for old, new in (*NO_WAY, JOIN_WORDS))), path)
    path = os.path.join(app, "css", "explore.css")
    write(re.sub(r"(?m)^\.x3d #list\{padding-top:8px\}.*\n", "", read(path)) + LIST_ROOM, path)


def arrow_lines(js):
    """map.js of the ski pages with ARROW_LINES in it; one that has them already stays as it is."""
    return js if "function arrowLines(" in js else swap(js, *ARROW_LINES)


# A tap on a run opens a bubble with how steep it is (the owner's ask, 26 Dec 2026). The run's own page, with sun and the rest, is one button further.
BUBBLE = [("if (source !== 'areas' && extras.canReach(source, f)) {", "if (source !== 'areas' && !(facts && facts.park) && extras.canReach(source, f)) {", 1),
          ("    function show1(at, source, f) { if (!(explore && source === 'runs' && explore.run(f.properties.name))) popup(at, source, f); }",
           "    function show1(at, source, f) { popup(at, source, f, explore && explore.facts && source === 'runs' && explore.facts(f.properties.name)); }", 1),
          ("    // A named run has a page of its own in the list, anything else gets a small bubble.\n", "    // Every tap gets a small bubble. A named run has a page of its own too: facts are the numbers on it.\n", 1),
          ("    function popup(at, source, f) {\n", "    function popup(at, source, f, facts) {\n", 1),
          ("      lines(source, p).forEach(", "      (facts ? facts.lines : lines(source, p)).forEach(", 1),
          ("      var pr = source === 'runs' && profile(f);", "      var pr = facts || (source === 'runs' && profile(f));", 1),
          ("        e.textContent = 'Average slope ' + pr.avg + '°, steepest part about ' + pr.deg + '°'; d.appendChild(e);",
           "        e.textContent = 'Average slope ' + pr.avg + '°, steepest part about ' + pr.deg + '°'; e.className = 'slope'; d.insertBefore(e, g);", 1),
          ("      open = new maplibregl.Popup({ maxWidth: '280px' }).setLngLat(at).setDOMContent(d).addTo(map);",
           "      if (facts) {\n        var m = document.createElement('button'); m.type = 'button'; m.className = 'btn'; m.textContent = 'More about this run';\n"
           "        m.addEventListener('click', function () { explore.run(p.name); }); d.appendChild(m);\n      }\n"
           "      open = new maplibregl.Popup({ maxWidth: '280px' }).setLngLat(at).setDOMContent(d).addTo(map);\n"
           "      if (facts) { var mine = open; facts.light(true); open.on('close', function () { if (open === mine) facts.light(false); }); }", 1)]
FACTS = [("    return { run: run, cable:", """    // What the bubble on a tapped run says: the same numbers as the run's page
    function facts(n) {
      var r = info && info[n]; if (!r) return null;
      if (at !== null) { gone(); if (!$('run').hidden) o.sheet(innerWidth > 900 ? 'list' : null, true); }
      var out = [WORD[r.c] + (r.mixed ? '. Parts of it are easier.' : ''), 'Drops ' + W.high(r.drop) + ' over ' + far(r.ft)], hi = Math.max.apply(null, r.h), d = 'M0 54';
      if (r.ids.some(function (id) { return byId[id].properties.harder; })) out.push("The resort's own sources disagree. The harder rating is shown.");
      if (r.c === 'route') out.push('Not groomed. For experienced skiers only.');
      if (r.off) out.push("Not on the resort's list. Ask ski patrol first.");
      if (r.ids.length > r.way.length) out.push('Mapped in ' + r.ids.length + ' pieces. The numbers are for the longest way down.');
      r.h.forEach(function (v, k) { d += 'L' + (k / (r.h.length - 1) * 230).toFixed(1) + ' ' + (50 - v / Math.max(30, hi) * 46).toFixed(1); });
      return { lines: out, path: d + 'L230 54Z', w: 230, h: 54, park: r.c === 'park', avg: r.avg, deg: r.max, light: function (yes) { if (yes) pick(r.ids); else if (at === null) pick([]); } };
    }
    return { run: run, facts: facts, cable:""", 1)]


def dashed(html, runs):
    """The page lists the dashed lines by name. A name that is not drawn is taken out (Schweitzer and Silver Mountain had one each)."""
    drawn = {f["properties"].get("name") for f in runs}
    def names(m):
        listed = unescape(m[1]).split(", ")
        keep = [n for n in listed if n in drawn or n.endswith(" and more")]
        if keep != listed:
            print("not drawn, so taken out of the text:", ", ".join(n for n in listed if n not in keep))
        if not keep:
            raise SystemExit("no dashed line in the text is on the map: look at the page")
        return f"Dashed lines ({escape(', '.join(keep))}) are"
    return re.sub(r"Dashed lines \((.*?)\) are", names, html)


# A mapped building lower than this (metres) cannot hold a lift's station: the station is drawn as well
LOW = 3.2


def station(p):
    """How long the drawn station of a lift is, in metres (as kind() in tools/ski_cable.js), and the ground (square metres) a mapped building needs to stand for it."""
    t, n = p.get("type") or "", p.get("seats")
    return (26, 56) if re.search("gondola|tram", t, re.I) else (5.5, 8) if not n else (21, 56) if re.search("high-speed", t, re.I) or n >= 8 else (12, 56)


def buildings(walls):
    """The parts of each building together: its outer ring, its full height and its ground. In the file a wall comes first, then the steps of its roof."""
    out = []
    for f in walls:
        p, g = f["properties"], f["geometry"]["coordinates"]
        if p.get("k") == "wall" or not out:
            rings = [q[0] for q in (g if f["geometry"]["type"] == "MultiPolygon" else [g])]
            out.append({"rings": rings, "hi": 0, "area": max(abs(sum(a[0] * b[1] - b[0] * a[1] for a, b in zip([(x - r[0][0], y - r[0][1]) for x, y, *_ in r], [(x - r[0][0], y - r[0][1]) for x, y, *_ in r[1:]]))) / 2 * 111320 * 110950 * math.cos(math.radians(r[0][1])) for r in rings), "parts": []})
        out[-1]["hi"] = max(out[-1]["hi"], p.get("hi") or 0)
        out[-1]["parts"].append(f)
    return out


def housed(walls, line, end, p):
    """Is a mapped building already standing where this end of a lift has its station? Then none is drawn there (tools/ski_cable.js). A hut or a very low one does not count."""
    a, b = (line[-1], line[-2]) if end else (line[0], line[1])
    kx, ky = 111320 * math.cos(math.radians(a[1])), 110950
    dx, dy = (b[0] - a[0]) * kx, (b[1] - a[1]) * ky
    long = math.hypot(dx, dy) or 1
    spots = [(dx / long * s, dy / long * s) for s in (0, 4, 8)]
    for one in walls:
        if one["hi"] < LOW or one["area"] < station(p)[1]:
            continue
        for ring in one["rings"]:                   # a courtyard counts as building: no station is drawn in one either
            if abs(ring[0][0] - a[0]) * kx > 150 or abs(ring[0][1] - a[1]) * ky > 150:
                continue
            q = [((c[0] - a[0]) * kx, (c[1] - a[1]) * ky) for c in ring]
            for x, y in spots:
                inside = False
                for (x0, y0), (x1, y1) in zip(q, q[1:]):
                    if (y0 > y) != (y1 > y) and x < (x1 - x0) * (y - y0) / (y1 - y0) + x0:
                        inside = not inside
                if inside:
                    return one
    return None


# Lifts whose mapped line stops short of the station in the photo: the end's true place, and what the page says about it
STRETCH = {"mt-bachelor": {"Skyliner Express": ("bottom", [-121.667026, 44.000493],
    "OpenStreetMap ends the Skyliner Express about 110 feet short of its bottom station. Here the line goes on to the station, as in the aerial photo.")}}


# Lifts by their number in OpenStreetMap, named and described as the resort itself does (their own pages, read on 27 December 2026).
LIFT_FACTS = {
    "alta": {10136602: {"type": "High-speed 6-person chair"}},                                  # alta.com: timeline and lift status
    "jackson-hole": {15779211: {"type": "High-speed 4-person chair"},                           # jacksonhole.com: the new, detachable Thunder
                     1528570923: {"name": "Sweetwater Gondola, lower section"}, 1125559595: {"name": "Sweetwater Gondola, upper section"}},
    "crystal-mountain": {49962026: {"name": "Green Valley Express", "type": "High-speed 4-person chair"}},      # its table of lifts
    "kirkwood": {130101297: {"name": "#12 Ski School Magic Carpet"}, 258132361: {"name": "#13 Public Magic Carpet"}}}      # its lift status
# Left out on purpose: a hotel's own lift (Directions would send everybody over it), and a tow that OpenStreetMap does not name (Jackson Hole, way 1363486566).
LIFT_NOTES = {"alta": ("The tow and chair that belong to hotels are not drawn.", "The Rustler Lift and the Alta Lodge tow, which serve hotels, are not drawn.")}


def lift_facts(slug):
    """LIFT_FACTS and LIFT_NOTES into the page. Safe to run again."""
    path, page = os.path.join(ROOT, "ski", slug, "data", "lifts.geojson"), os.path.join(ROOT, "ski", slug, "index.html")
    if slug in LIFT_NOTES and os.path.exists(page) and LIFT_NOTES[slug][1] not in read(page):
        write(swap(read(page), (*LIFT_NOTES[slug], 1)), page)
    if slug not in LIFT_FACTS:
        return
    d = json.loads(read(path))
    here = {f["properties"]["osm_id"]: f["properties"] for f in d["features"]}
    for i, facts in LIFT_FACTS.get(slug, {}).items():
        if i not in here:
            raise SystemExit(f"{slug}: no lift with the number {i} any more: look at LIFT_FACTS")
        here[i].update(facts)
    d["features"].sort(key=lambda f: f["properties"]["name"])
    write(json.dumps(d, ensure_ascii=False, separators=(",", ":")), path)


def stretch(slug):
    """Bring those lifts to their stations, and say so in the page's notes. Safe to run again."""
    if slug not in STRETCH:
        return
    path, page = os.path.join(ROOT, "ski", slug, "data", "lifts.geojson"), os.path.join(ROOT, "ski", slug, "index.html")
    lifts = json.loads(read(path))
    here = {f["properties"]["name"]: f["geometry"]["coordinates"] for f in lifts["features"]}
    for name, (end, at, note) in STRETCH[slug].items():
        if name not in here:
            raise SystemExit(f"{slug}: no lift called {name} any more: look at STRETCH")
        i = 0 if end == "bottom" else -1
        here[name][i] = at + here[name][i][2:]          # the ground is level there: the same height
        if os.path.exists(page) and note not in read(page):
            write(swap(read(page), ("What this map is missing</h2><ul>", f"What this map is missing</h2><ul><li>{note}</li>", 1)), page)
    write(json.dumps(lifts, ensure_ascii=False, separators=(",", ":")), path)


def until_done(out):
    """A map already here comes back whole when an import stops halfway. Call the answer once the new one is complete."""
    kept = os.path.join(tempfile.mkdtemp(prefix="ski-"), "before")
    if os.path.exists(out):
        shutil.copytree(out, kept)

    def back():
        shutil.rmtree(out, ignore_errors=True)
        if os.path.exists(kept):
            shutil.move(kept, out)
        shutil.rmtree(os.path.dirname(kept), ignore_errors=True)
        print(f"stopped halfway: {out} is as it was before")
    atexit.register(back)

    def done():
        atexit.unregister(back)
        shutil.rmtree(os.path.dirname(kept), ignore_errors=True)
    return done


def towers(slug, osm):
    """Give each lift in ski/<slug> its real towers, in the order of its line. They are marked one by one in OpenStreetMap."""
    lift_facts(slug)
    stretch(slug)
    path = os.path.join(ROOT, "ski", slug, "data", "lifts.geojson")
    lifts = json.loads(read(path))
    osm = osm or next((p for p in (os.path.join(ROOT, "workshop", d, "resorts", slug, "data", "osm.json") for d in ("ski-maps-overnight", "ski-maps")) if os.path.exists(p)), None)
    if not osm:
        raise SystemExit(f"no OpenStreetMap file found for {slug}: say where it is with --osm")
    every = json.loads(read(osm))["elements"]
    pylons = {e["id"]: [round(e["lon"], 6), round(e["lat"], 6)] for e in every if e["type"] == "node" and (e.get("tags") or {}).get("aerialway") == "pylon"}
    ways = {e["id"]: e for e in every if e["type"] == "way"}
    count, walls = 0, buildings(json.loads(storage.big(slug, "data/buildings.geojson"))["features"])
    for f in lifts["features"]:
        f["properties"].pop("towers", None)
        f["properties"]["housed"] = [bool(housed(walls, f["geometry"]["coordinates"], end, f["properties"])) for end in (0, 1)]
        way, line = ways.get(f["properties"].get("osm_id")), f["geometry"]["coordinates"]
        if not way:
            continue
        up = [pylons[n] for n in way["nodes"] if n in pylons]
        def far(a, b):
            return ((a[0] - b[0]) * 0.72) ** 2 + (a[1] - b[1]) ** 2
        if len(up) > 1 and far(up[0], line[0]) > far(up[-1], line[0]):
            up.reverse()
        # One tower on a long lift is a map half made: better none than a cable that sags through the hill
        if len(up) > 1 or (up and len(line) <= 4):
            f["properties"]["towers"] = up
            count += 1
    write(json.dumps(lifts, ensure_ascii=False, separators=(",", ":")), path)
    print(f"{slug}: {count} of {len(lifts['features'])} lifts hang from their real towers")


# The ski project's own check of 27 December 2026. HARDER: the resort's sources disagree and the harder rating is drawn, so the page says it. BOTH_WAYS: gondolas ridden down
# as well, by the resort's own words. REACHED: the page said that Directions cannot lead there, and they do.
HARDER = {"beaver-creek": ["Borders Skiway", "Borders Pines Chateau Skiway", "Roughlock"], "brian-head": ["Race Course", "Georg's Rock Run"], "pajarito": ["Bruce's Blvd West"],
          "ski-apache": ["Upper Spruce", "Snow Park"], "snowmass": ["Cabin"], "sunlight": ["Gnarly Knob"]}
BOTH_WAYS = {"breckenridge": ["BreckConnect Gondola"], "snowmass": ["Sky Cab"], "park-city": ["Canyons Village Skyway"]}
REACHED = {"angel-fire": ["Dream Catcher"], "grand-targhee": ["Little Big Horn", "Lower Exhibition"], "saddleback": ["Tight Line", "Morning Glory"],
           "snowbird": ["Split Rock Gully"], "steamboat": ["Alarm Clock"]}
# The only way there goes up more than 50 ft on a run, and Directions never do that (climbs() in route.js, 27 December 2026)
# Words of a finished page that its own data proves wrong
TEXTS = {"loup-loup": [("On 25 Dec 2026 the opening day had not been announced.", "It opened for the winter on 28 Dec 2026.")],
         "teton-pass-montana": [("It is not known if the No-Name Lift runs this season.", "The ski area's own trail map says that the No-Name Lift is not operating.")],
         "pico": [("The two Bonanza carpets are new and are not on OpenStreetMap. The old Bonanza chair there is left out.", "The old Bonanza chair on OpenStreetMap is left out.")],
         "lee-canyon": [("Wild West Bowl, a 4-person chair, is new this winter and open. It is not drawn yet: OpenStreetMap has only the plan for it, not the lift as built. Its runs are not drawn either: Double Barrel, Gunslinger, Hipshot, Rifleman, and Upper and Lower Wagon Train. See leecanyonlv.com/lifts-and-trails.", "Also not drawn: the runs Hip Shot, Upper Wagon Trail and Lower Wagon Trail, next to Wild West Bowl.")],
         "49-degrees-north": [("The ski area lists no ski patrol phone number that we found. Lift operators can call patrol by radio.", "Any mountain employee can call ski patrol by radio, the ski area writes.")],
         "attitash": [("Bumper, Mythmaker, Quiver Glade", "Bumper, Quiver Glade"),
                      ("6 dashed black lines without a name are on OpenStreetMap only.", "One dashed black line and five black outlines without a name are on OpenStreetMap only.")]}
UPHILL = {"ferguson-ridge": ["Harold's Revenge"], "kirkwood": ["Conestoga"], "mission-ridge": ["Central 3", "Jackson's"], "snowbasin": ["Easter Bowl", "Shooting Star"],
          "sugarloaf": ["Birler Glade Two", "Edger Glade One", "Edger Glade Two", "Logging Road", "Sweeper Glade One", "Sweeper Glade Two"]}


def patrol(slug, html):
    """The number of the ski patrol where the finished page has none (data/ski_patrol.json: read on the resort's own page, with that page and the day). Check: tools/check_ski_patrol.py"""
    html = re.sub(r'href="tel:\+1(\d{10})(\d+)"', r'style="display:inline-flex;align-items:center;min-height:44px" href="tel:+1\1,\2"', html)          # an extension is dialed after the number, not as more digits of it
    q = json.loads(read(ROOT, "data", "ski_patrol.json")).get(slug)
    older = r'(?<=<p>Ski Patrol: )<a class="tel"[^>]*>[^<]*</a> while lifts run\. Outside operating hours call (?=<a href="tel:911">)'          # a number without its page and day (written by the ski project): never shown
    html = re.sub(older, "No patrol phone number was found. In an emergency tell any lift operator or call ", html)
    if not q:
        return html
    if "number" not in q:          # no number for the patrol, but the resort says what to do
        def link(u, words):
            return f'<a href="{escape(u)}" target="_blank" rel="noopener">{words}</a>'
        said = f' The resort writes: “{escape(q["asks"])}” ({link(q["page"], "its own page")}, read {escape(q["read"])}).'
        if "more" in q:
            said += f' {escape(q["more"][2])} “{escape(q["more"][0])}” ({link(q["more"][1], "that page")}, read {escape(q["read"])}).'
        return re.sub(r'(<p>Ski Patrol: No patrol phone number was found\. [^\n]*?<a href="tel:911">911</a>\.)[^\n]*?</p>', lambda m: m[1] + said + "</p>", html, count=1)
    # The finished page's older words that there is none
    none = r"(No ski patrol phone number (?:was found|is published)|No phone number of the ski patrol was found on the resort(?:'|&#x27;|’)s pages)\."
    html = re.sub(r"<li>" + none + r"</li>", "", html)
    html = re.sub(r" ?" + none, "", html).replace("<li>No ski patrol phone number or patrol stations could be read on the ski area&#x27;s pages.</li>", "<li>No patrol stations could be read on the ski area&#x27;s pages.</li>")
    def tel(n, ext=None):
        return f'<a class="tel" style="display:inline-flex;align-items:center;min-height:44px" href="tel:+1{n.replace("-", "")}{"," + ext if ext else ""}">({n[:3]}) {n[4:]}{" ext. " + ext if ext else ""}</a>'
    new = ((f'{escape(q["label"])} ' if "label" in q else "") + tel(q["number"], q.get("ext")) + (f' ({escape(q["only"])})' if "only" in q else "")
           + "".join(f", {escape(name)} {tel(*n)}" for name, *n in q.get("also", []))
           + f', from <a href="{escape(q["page"])}" target="_blank" rel="noopener">the resort’s own page</a>, read {escape(q["read"])}. '
           + (f'The resort writes: “{escape(q["words"])}.” If no lifts run or nobody answers, call ' if "words" in q else
              f'The resort writes: “{escape(q["asks"])}.” You can also call the patrol of your side or tell any lift operator. Emergency: ' if "asks" in q else
              "The resort asks that when a life is in danger you call 911 first, then patrol. You can also tell any lift operator. Emergency: " if "first911" in q else
              f"In an emergency call {'the patrol of your side' if 'also' in q else 'it'}, tell any lift operator or call "))
    old = "No patrol phone number was found. In an emergency tell any lift operator or call "
    ours = r'(?<=<p>Ski Patrol: )[^\n]*?the resort’s own page</a>, read [^\n]*?(?=<a href="tel:911">)'          # written by an earlier run
    return html if new in html else re.sub(ours, lambda m: new, html, count=1) if re.search(ours, html) else swap(html, (old, new, 1))


# data/ski_new_lifts.json: lifts that are new for the 2026-27 season and not drawn, or drawn but not running yet, each read on the resort's own page: the words, the page, the day.
# `off` names lifts that are drawn but that the ski area says are not operating: Directions never use them (off_lifts(), OFF_LIFT).
# They stand first under "What this map is missing". Take an entry out when OpenStreetMap has the lift, or when it runs.
def lifts_new():
    return {k: (v["words"], v["page"], v["read"]) for k, v in json.loads(read(ROOT, "data", "ski_new_lifts.json")).items()}


OFF_LIFT = ("if (/tub/i.test(f.properties.type)) return;                       // tubing only",
            "if (/tub/i.test(f.properties.type) || f.properties.off) return;   // tubing only, or not operating (data/ski_new_lifts.json)")


def off_lifts(slug):
    """Marks the lifts Directions must not use. Stops if one is no longer there: look again then."""
    path = os.path.join(ROOT, "ski", slug, "data", "lifts.geojson")
    d, off = json.loads(read(path)), json.loads(read(ROOT, "data", "ski_new_lifts.json")).get(slug, {}).get("off", [])
    if not off and not any("off" in f["properties"] for f in d["features"]):
        return
    gone = set(off) - {f["properties"]["name"] for f in d["features"]}
    if gone:
        raise SystemExit(f"{slug}: no lift called {', '.join(gone)}: look at data/ski_new_lifts.json")
    for f in d["features"]:
        f["properties"].pop("off", None)
        if f["properties"]["name"] in off:
            f["properties"]["off"] = True
    write(json.dumps(d, ensure_ascii=False), path)


def today(slug, html):
    """"Open today" on the page and on the main map's card lead to the same page of the resort (`report` in SKI, js/map.js)."""
    m = re.search(r"\{ id: '" + re.escape(slug) + r"',[^\n]*?report: '([^']+)'", read(ROOT, "js", "map.js"))
    return re.sub(r'(<a [^>]*href=")[^"]*("[^>]*>Open today)', lambda k: k[1] + escape(m[1]) + k[2], html) if m else html


def new_lifts(slug, html):
    html = re.sub(r'<li class="new-lift">.*?</li>', "", html, flags=re.S)
    if slug not in lifts_new():
        return html
    words, url, day = lifts_new()[slug]
    if slug == "angel-fire":          # the finished page's older words about the same lift
        html = re.sub(r"<li>Angel Express, a new six-seat chair, is not drawn\..*?</li>", "", html, flags=re.S)
    if slug == "lutsen":
        html = re.sub(r"<li>Timberjack Tow is on the resort.*?</li>", "", html, flags=re.S)
    line = f'<li class="new-lift">{escape(words)} <a href="{escape(url)}" rel="noopener">The resort\'s own page</a>, read {day}.</li>'
    html, n = re.subn(r"(What this map is missing</h2><ul>)", lambda m: m[1] + line, html, count=1)
    if n != 1:
        raise SystemExit(f"{slug}: no list of what the map is missing")
    return html


ROUNDED = {"vail"}          # its data/info.geojson still holds rounded numbers: USGS's heights there have changed since (28 Dec 2026), so it cannot be measured again alike


def degrees(slug, html):
    """By the colors of the steepness: how the numbers are cut. True only for maps whose data/info.geojson cuts to whole degrees (all but ROUNDED since 28 December 2026)."""
    line = "<p>Whole degrees, cut down: 29.9° shows as 29°.</p>"
    if slug in ROUNDED or line in html:
        return html
    html, n = re.subn(r'(<div id="key-steep" hidden>.*?</ul>)', lambda m: m[1] + line, html, count=1, flags=re.S)
    if n != 1:
        raise SystemExit("no key for the steepness")
    return html


def corrections(slug):
    """What the finished page has wrong, put right: summit heights (PEAKS) and restrooms no source marks. Stops if one is no longer there: look again then."""
    off_lifts(slug)
    for n, wrong, put in (("peaks", PEAKS.get(slug, {}), "ft"), ("places", dict.fromkeys(NO_RESTROOMS.get(slug, []), False), "restrooms")):
        if not wrong:
            continue
        path = os.path.join(ROOT, "ski", slug, "data", n + ".geojson")
        d = json.loads(read(path))
        here = {f["properties"]["name"]: f["properties"] for f in d["features"]}
        for name, value in wrong.items():
            if name not in here:
                raise SystemExit(f"{slug}: nothing called {name} in {n} any more: look at PEAKS and NO_RESTROOMS")
            here[name][put] = value
        write(json.dumps(d, ensure_ascii=False), path)
    if slug in NO_PLACES:
        path = os.path.join(ROOT, "ski", slug, "data", "places.geojson")
        d = json.loads(read(path))
        d["features"] = [f for f in d["features"] if f["properties"]["name"] not in NO_PLACES[slug]]
        write(json.dumps(d, ensure_ascii=False), path)
    path = os.path.join(ROOT, "ski", slug, "data", "places.geojson")          # "Ski Patrol, Ski patrol, base": said twice
    if os.path.exists(path):
        write(re.sub(r'"Ski patrol\b', '"Ski Patrol', re.sub(r'"Ski Patrol, (?=[Ss]ki [Pp]atrol|First aid|Patrol headquarters)', '"', read(path))), path)
    if slug in NO_PEAKS:
        path = os.path.join(ROOT, "ski", slug, "data", "peaks.geojson")
        d = json.loads(read(path))
        d["features"] = [f for f in d["features"] if f["properties"]["name"] not in NO_PEAKS[slug]]
        write(json.dumps(d, ensure_ascii=False), path)
    for n, kind, names in (("runs", "harder", HARDER.get(slug, [])), ("lifts", "both_ways", BOTH_WAYS.get(slug, []))):
        if not names:
            continue
        path = os.path.join(ROOT, "ski", slug, "data", n + ".geojson")
        d = json.loads(read(path))
        mine = [f["properties"] for f in d["features"] if f["properties"].get("name") in names]
        if {q["name"] for q in mine} != set(names):
            raise SystemExit(f"{slug}: not every one of {names} is in {n} any more: look at HARDER and BOTH_WAYS")
        if not all(q.get(kind) for q in mine):
            for q in mine:
                q[kind] = True
            write(json.dumps(d, ensure_ascii=False, separators=(",", ":")), path)
    page = os.path.join(ROOT, "ski", slug, "index.html")
    if slug in REACHED and os.path.exists(page):
        def left(m):                                 # the names Directions do lead to; an empty list takes its line with it
            keep = [n for n in unescape(m[1]).split(", ") if n not in REACHED[slug]]
            return f"<li>Directions cannot lead to: {escape(', '.join(keep))}. {m[2]}</li>" if keep else ""
        write(re.sub(r"<li>Directions cannot lead to: (.*?)\. (They start.*?|It starts.*?)</li>", left, read(page)), page)
    if slug in UPHILL and os.path.exists(page) and "climb of more than 50 ft" not in read(page):
        html, n = re.subn(r"(What this map is missing</h2><ul>.*?)</ul>", lambda m: m[1] + f"<li>Directions do not lead to: {escape(', '.join(UPHILL[slug]))}. Getting there takes a climb of more than 50 ft on a run.</li></ul>",
                          read(page), count=1, flags=re.S)
        if n != 1:
            raise SystemExit(f"{slug}: no list of what the map is missing")
        write(html, page)
    if os.path.exists(page):
        write(today(slug, degrees(slug, new_lifts(slug, patrol(slug, read(page))))), page)
    for old, new in TEXTS.get(slug, []) if os.path.exists(page) else []:
        if new not in read(page) or old in read(page):
            write(swap(read(page), (old, new, 1)), page)
    if slug in REPORTS and os.path.exists(page):
        old, new = ('href="%s"' % u for u in REPORTS[slug])
        if new not in read(page):
            write(swap(read(page), (old, new, 1)), page)
    for old, new in NAMES.get(slug, {}).items():
        texts = [os.path.join(ROOT, "ski", slug, *n.split("/")) for n in ("data/runs.geojson", "data/info.geojson", "index.html")]
        texts = [t for t in texts if os.path.exists(t)]
        if not any(old in read(t) or new in read(t) for t in texts):
            raise SystemExit(f"{slug}: no run called {old} any more: look at NAMES")
        for t in texts:
            write(read(t).replace(old, new), t)


def no_way(slug):
    """What Directions cannot do, in the page's list of what is missing: asked of the route code itself (tools/ski_ways.js), so it changes with the runs."""
    page = os.path.join(ROOT, "ski", slug, "index.html")
    html = re.sub(r'<li data-noway>.*?</li>', "", read(page), flags=re.S)
    if json.loads(read(ROOT, "ski", slug, "data", "lifts.geojson"))["features"] and not re.search(r"#go-dir[^}]*display: ?none", html):      # some maps come without Directions
        got = json.loads(subprocess.run(["node", os.path.join(ROOT, "tools", "ski_ways.js"), slug], check=True, capture_output=True, text=True).stdout)

        def named(names):
            return escape(", ".join(names if len(names) < 17 else names[:15])) + (f" and {len(names) - 15} more" if len(names) > 16 else "")
        if "joins" in json.loads(read(ROOT, "ski", slug, "data", "runs.geojson")):      # a join can lead to a run the page still calls out of reach: that list is made again
            never = [n for n in got["never"] if n not in UPHILL.get(slug, [])]
            html, n = re.subn(r"<li>Directions cannot lead to: .*?\. (They start.*?|It starts.*?)</li>", lambda m: f"<li>Directions cannot lead to: {named(never)}. {m[1]}</li>" if never else "", html, flags=re.S)
            if n != 1 and never:          # the line goes when every run is reached, and stays gone
                raise SystemExit(f"{slug}: no line of runs Directions cannot lead to")
        said = [(got["lifts"], "The map data has almost no way to these lifts, so Directions seldom lead there: {}."),
                (got["tops"], "The map data does not join the top of these lifts to the rest: {}. From there Directions lead nowhere, or only to a few spots close by."),
                (got["places"], "The map data does not join these places to the rest: {}. From there Directions lead nowhere, or only to a few spots close by."),
                (got["runs"], "The map data does not join these runs to the rest: {}. From there Directions lead nowhere, or only to a few spots close by."),
                (got["parts"], "Not all parts of this ski area are joined in the map data. Directions find no way between some of them.")]
        more = "".join(f"<li data-noway>{text.format(named(x)) if isinstance(x, list) else text}</li>" for x, text in said if x)
        html, n = re.subn(r"(What this map is missing</h2><ul>.*?)</ul>", lambda m: m[1] + more + "</ul>", html, count=1, flags=re.S)
        if n != 1:
            raise SystemExit(f"{slug}: no list of what the map is missing")
    write(html, page)


def slopes(slug):
    """How steep each named run is, for its popup on the main map: the numbers of the ski page (data/info.geojson)."""
    name = unescape(re.search(r"</a><span>([^<]+)</span></h1>", read(ROOT, "ski", slug, "index.html")).group(1))
    info = json.loads(read(ROOT, "ski", slug, "data", "info.geojson"))
    for a in areas.AREAS:
        for path in (os.path.join(ROOT, "data", *([] if a == "granite" else [a]), "ski_runs.geojson"), os.path.join(ROOT, "layers", a, "ski_runs.json")):
            if not os.path.exists(path):
                continue
            old = read(path)
            d = json.loads(old)
            mine = [f["properties"] for f in d["features"] if f["properties"].get("resort") == name]
            for p in mine:
                r = info.get(p.get("name"))
                p.pop("avg", None)
                p.pop("steep", None)
                if r:
                    p.update(avg=r["avg"], steep=r["max"])
            if mine:
                write(json.dumps(d, separators=(",", ":")) if path.endswith(".json") else json.dumps(d), path)


OLD_FIRST = """function first(ask, copy, wait) {                  // the network's answer, or the copy when it fails or takes too long
  return new Promise(function (done) {
    var t = setTimeout(function () { done(copy()); }, wait);
    ask.then(whole).then(function (r) { clearTimeout(t); done(r.status >= 500 ? copy() : r); }, function () { clearTimeout(t); done(copy()); });
  });
}
"""
CALM_FIRST = """var waiting = {}, same = {};                      // same: pages from the network that are the saved one, letter for letter. waiting: what such a page still waits for: once one file has taken too long, all its others come from the copy at once
function first(ask, copy, wait, who) {             // the network's answer, or the copy when it fails or takes too long
  return new Promise(function (done) {
    var list = who ? waiting[who] = waiting[who] || [] : [], t = setTimeout(function () { if (who) fromCopy[who] = true; list.slice().forEach(function (f) { f(); }); }, wait);
    function end() { clearTimeout(t); list.splice(list.indexOf(give), 1); if (who && !list.length && waiting[who] === list) delete waiting[who]; }
    function give() { end(); done(copy()); }
    list.push(give);
    ask.then(whole).then(function (r) { if (list.indexOf(give) < 0) return; if (r.status >= 500) give(); else { end(); done(r); } }, function () { if (list.indexOf(give) >= 0) give(); });
  });
}
"""


def calm(sw):
    """28 December 2026: a signal that stalls made a saved page wait for one file after another, 25 seconds each."""
    if "var waiting = {}" in sw:
        return sw
    return swap(sw, (OLD_FIRST, CALM_FIRST, 1), ("copy, page ? 5000 : 25000);", "copy, page ? 5000 : 25000, same[ev.clientId] ? ev.clientId : '').then(alike);", 1),
                ("      if (!hit) return fetch(r);\n", """      function alike(r) {          // a newer page than the saved one never gets the old files early. Only pages that carry the code of their files: without it a page can look the same and its files be newer
        if (!page || !ev.resultingClientId || fromCopy[ev.resultingClientId]) return r;
        return Promise.all([r.clone().text(), hit.clone().text()]).then(function (t) { if (t[0] === t[1] && / data-code="/.test(t[0])) { if (Object.keys(same).length > 20) same = {}; same[ev.resultingClientId] = true; } return r; }, function () { return r; });
      }
      if (!hit) return fetch(r);
""", 1))


def newest(sw, slug):
    """The page and its files come from the network first; the saved copy is for no signal, or a very weak one. A page opened from
    the copy takes all its files from it, never a mix. Before 27 December 2026 the copy came first, so visitors kept seeing old pages:
    a page opened by such a worker is loaded again, once, when this one takes over."""
    if "function first(" in sw:
        return calm(sw)
    far = "FAR" in sw
    head, tail = sw.split("self.addEventListener('activate'", 1)
    tail = f"""self.addEventListener('activate', function (ev) {{
  ev.waitUntil(caches.keys().then(function (ks) {{
    var old = ks.filter(function (k) {{ return k.indexOf('shell-{slug}-') === 0 && k !== SHELL; }});
    return caches.open(SHELL).then(function (c) {{ return c.put('/net-first', new Response('1')); }})
      .then(function () {{ return Promise.all(old.map(function (k) {{ return caches.open(k).then(function (c) {{ return c.match('/net-first'); }}); }})); }})
      .then(function (marks) {{
        var again = marks.some(function (m) {{ return !m; }});
        return Promise.all(old.map(function (k) {{ return caches.delete(k); }})).then(function () {{ return self.clients.claim(); }})
          .then(function () {{ return again ? self.clients.matchAll({{ type: 'window' }}) : []; }})
          .then(function (w) {{ w.forEach(function (c) {{ if (/^\\/ski\\/{slug}\\/?$/.test(new URL(c.url).pathname)) c.navigate('/ski/{slug}').catch(function () {{}}); }}); }});
      }});
  }}));
}});
var fromCopy = {{}};                                // pages opened from the saved copy
function whole(r) {{                              // all of it, not only its first bytes: a weak signal can stall half way
  if (!r.ok || !r.body || r.redirected || r.status !== 200) return r;
  return r.blob().then(function (b) {{ return new Response(b, {{ status: r.status, statusText: r.statusText, headers: r.headers }}); }});
}}
function first(ask, copy, wait) {{                  // the network's answer, or the copy when it fails or takes too long
  return new Promise(function (done) {{
    var t = setTimeout(function () {{ done(copy()); }}, wait);
    ask.then(whole).then(function (r) {{ clearTimeout(t); done(r.status >= 500 ? copy() : r); }}, function () {{ clearTimeout(t); done(copy()); }});
  }});
}}
self.addEventListener('fetch', function (ev) {{
  var r = ev.request, u = new URL(r.url){", far = u.href.indexOf(FAR) === 0" if far else ""};
  var key = {f"far ? '/ski/{slug}/' + u.href.slice(FAR.length).replace(/^[0-9a-f]{{12}}" + chr(92) + "//, '') : r" if far else "r"}, page = r.mode === 'navigate';
  if (r.method !== 'GET' || {"(!far && u.origin !== location.origin)" if far else "u.origin !== location.origin"} || u.pathname === '/ski/{slug}-sw.js' || /\\/pack\\.json$|\\.pdf$/.test(u.pathname)) return;
  // Saving a map asks with no-store: that must reach the server, not an older saved copy. (Reloading a page uses other words, and must work with no signal.)
  if (r.cache === 'no-store') return;
  ev.respondWith(caches.open(SHELL).then(function (c) {{ return c.match(page ? '/ski/{slug}/' : key, {{ ignoreSearch: true }}); }})
    .then(function (hit) {{ return hit || caches.match(key, {{ ignoreSearch: true }}); }})
    .then(function (hit) {{
      function copy() {{
        if (page && ev.resultingClientId) fromCopy[ev.resultingClientId] = true;
        return hit;
      }}
      if (!hit) return fetch(r);
      if (!page && (fromCopy[ev.clientId] || u.pathname.indexOf('/vendor/') === 0)) return hit;
      return first(fetch({'far ? r : ' if far else ''}new Request(r, {{ cache: 'no-cache' }})), copy, page ? 5000 : 25000);      // a new page waits long for its own files: old ones may not fit it
    }}));
}});
"""
    return calm(head + tail)


def worker(sw, slug, keep, stored):
    """The finished page's own worker, made to reach only this page: what it always keeps, and a version that changes when any of it does."""
    at = f"/ski/{slug}/"
    h = hashlib.sha256()
    for u in keep:
        with open(os.path.join(ROOT, u.replace("%20", " ").lstrip("/") + ("index.html" if u == at else "")), "rb") as f:
            h.update(u.encode() + f.read())
    sw = re.sub(r"var SHELL = 'shell-[^']+', FILES = \[.*?\];", lambda m: f"var SHELL = 'shell-{slug}-VERSION', FILES = {json.dumps(keep)};", sw, count=1, flags=re.S)
    sw = swap(sw, ("k.indexOf('shell-')", f"k.indexOf('shell-{slug}-')", 1), ("u.pathname === '/sw.js'", f"u.pathname === '/ski/{slug}-sw.js'", 1),
              ("caches.match('/')", f"caches.match('{at}')", 1),
              ("return c.match(r, { ignoreSearch: true }); })", f"return c.match(r.mode === 'navigate' ? '{at}' : r, {{ ignoreSearch: true }}); }})", 1),
              ("tools/build_site.py fills in", "tools/import_ski.py fills in", 1))
    if stored:                                       # the same file, from the storage or from this site: one saved copy, under its address here
        sw = swap(sw, ("'use strict';\n", f"'use strict';\nimportScripts('/js/storage.js');\nvar FAR = STORAGE + 'ski/{slug}/';\n", 1),
                  ("var r = ev.request, u = new URL(r.url);\n", "var r = ev.request, u = new URL(r.url), far = u.href.indexOf(FAR) === 0;\n"
                   f"  var key = far ? '{at}' + u.href.slice(FAR.length).replace(/^[0-9a-f]{{12}}\\//, '') : r;\n", 1),
                  ("|| u.origin !== location.origin ||", "|| (!far && u.origin !== location.origin) ||", 1),
                  (f"'{at}' : r, {{", f"'{at}' : key, {{", 1), ("caches.match(r, {", "caches.match(key, {", 1))
    sw = newest(sw, slug)
    h.update(sw.encode())
    return swap(sw, ("VERSION'", h.hexdigest()[:12] + "'", 1))


# "Look around" (tools/ski_look.js): the 3D code lets the standing view take the ground, the trees and the camera over, and gives them back.
LOOK_3D = [("  function trees(base, about, tall) {", "  function trees(base, about, tall, from) {", 1),
           ("uniform float tall;out vec3 col;void main(){float h=", "uniform float tall;uniform vec3 eye;out vec3 col;void main(){if(eye.z>0.&&distance(t.xy*box.xy,eye.xy)<eye.z){gl_Position=vec4(2.,2.,2.,1.);return;}float h=", 1),
           ("['m', 'box', 'tall'].forEach", "['m', 'box', 'tall', 'eye'].forEach", 1),
           ("        if (!n) return;\n", "        if (!n) return;\n        var still = from(), e = still && still();          // looking around: real height, none beside the eye, fewer on a phone. Nothing while it arrives\n        if (still && !e) return;\n", 1),
           ("gl.uniform1f(u.tall, tall);", "gl.uniform1f(u.tall, e ? 1 : tall); gl.uniform3f(u.eye, e ? (e.x - at.x) / unit : 0, e ? (e.y - at.y) / unit : 0, e ? e.clear : 0);", 1),
           ("gl.drawArraysInstanced(gl.TRIANGLES, 0, 54, n);", "gl.drawArraysInstanced(gl.TRIANGLES, 0, 54, e ? Math.min(n, e.most) : n);", 1),
           ("trees(o.files, get('trees'), TALL)", "trees(o.files, get('trees'), TALL, function () { return still; })", 1),
           ("if (ground && !map.handlers._terrainMovement) {", "if (ground && !still && !map.handlers._terrainMovement) {", 1),
           ("map.on('moveend', function () { trip = null; if (is3d) {", "map.on('moveend', function () { trip = null; if (is3d && !still) {", 1),
           ("told = 0, cables = null;\n", """told = 0, cables = null, real = null, still = null, watch = null;          // still: looking around, the one who says where the eye is
    function land(times) {
      map.setTerrain(times ? { source: 'dem', exaggeration: times } : null);
      if (!map.terrain) return;
      map.terrain.meshSize = innerWidth > 900 ? 232 : 176;          // finer ground than the usual 128. Over 240 does not fit the library's 16-bit counters
      map.terrain.getElevationForLngLatZoom = times === 1 ? real : ground;          // MapLibre 4.7.1, kept in site/vendor
    }
    function stand(yes, keep) {
      if (yes) {
        if (!hasDem) return false;
        if (!is3d) tilt(true, true);
        still = watch; land(1); map.setMaxPitch(85); cables.show(false);
      } else {
        still = null;
        if (!keep) { tilt(false, true); return true; }
        map.setMaxPitch(70); land(TALL); cables.show(true);
      }
      return true;
    }
""", 1),
           ("""      map.setTerrain(on ? { source: 'dem', exaggeration: TALL } : null);
      if (on && map.terrain) map.terrain.meshSize = innerWidth > 900 ? 232 : 176;          // finer ground than the usual 128. Over 240 does not fit the library's 16-bit counters
      if (on && map.terrain) map.terrain.getElevationForLngLatZoom = ground;          // MapLibre 4.7.1, kept in site/vendor
""", "      land(on ? TALL : 0);\n", 1),
           ("      ground = function (p) { return g(p) * TALL; };", "      real = g; ground = function (p) { return g(p) * TALL; };", 1),
           ("return { run: run, facts: facts,", "return { look: { ready: function () { return hasDem; }, on: function () { return is3d; }, real: function (p) { return real(p); }, stand: stand, watch: function (f) { watch = f; } }, run: run, facts: facts,", 1),
           ("cable: function (p, at) { return is3d && cables ? cables.hit(p, at) : null; }", "cable: function (p, at, most) { return is3d && cables && !still ? cables.hit(p, at, most) : null; }", 1)]
# The page's own compass must not turn the map while somebody stands in it
LOOK_EXTRAS = [("        .then(function () { busy = false;", "        .catch(function (e) { console.error(e); state.textContent = 'The map is saved, but this page could not check it. Close this panel and open it again.'; }).then(function () { busy = false;", 1),          # or one failure at the end would hold back every new version
               ("if (following && now - lastTurn > 90", "if (following && !document.documentElement.classList.contains('standing') && now - lastTurn > 90", 1),
               # Not in the middle of saving: the reload for a newer version (FRESH_PAGE) waits. Looking around sets the same mark, and only the last of the two takes it off
               ("busy = true; act.disabled = true;", "busy = true; act.disabled = true; document.documentElement.dataset.busy = document.documentElement.dataset.saving = '1';", 1),
               ("busy = false; act.disabled = false;", "busy = false; act.disabled = false; delete document.documentElement.dataset.saving; if (!document.documentElement.dataset.looking) delete document.documentElement.dataset.busy;", 1),
               ("    var MARK = o.base + 'saved.json', PRE =", "FRESH_PAGE    var MARK = o.base + 'saved.json', PRE =", 1)]
LOOK_MAP = [("    var open, extras, explore;\n", "    var open, extras, explore, look;\n", 1),
            ("function () { if (open) open.remove(); } });\n", "function () { if (open) open.remove(); } });\n      if (window.SkiLook && explore) look = window.SkiLook({ map: map, geo: geo, data: data, base: base, files: files, tiles: tiles, toast: toast, sheet: sheet, colors: COLOR, explore: explore.look,"
             "\n        closePopup: function () { if (open) open.remove(); }, spot: function () { return open && open.isOpen() ? open.getLngLat() : null; } });\n", 1),
            ("      open = new maplibregl.Popup({ maxWidth: '280px' })", "      if (look) look.offer(d, at);\n      open = new maplibregl.Popup({ maxWidth: '280px' })", 1),
            # A tap takes the nearest line: the one under the finger, not the one drawn on top. The lines to tap are 26 pixels wide.
            ("      var TAP = ['places', 'hit-lifts', 'hit', 'areas'];\n", """      function dotsTo(p, f) {                        // pixels from the finger to the line, as it is drawn
        var g = f.geometry, best = 1e9;
        (g.type === 'LineString' ? [g.coordinates] : g.type === 'MultiLineString' ? g.coordinates : []).forEach(function (c) {
          var a, b, i, x, y, t;
          for (i = 0; i < c.length; i++) {
            b = map.project(c[i]);
            if (i) { x = b.x - a.x; y = b.y - a.y; t = Math.max(0, Math.min(1, ((p.x - a.x) * x + (p.y - a.y) * y) / (x * x + y * y || 1))); best = Math.min(best, Math.hypot(a.x + x * t - p.x, a.y + y * t - p.y)); }
            a = b;
          }
        });
        return best;
      }
      var TAP = ['places', 'hit-lifts', 'hit', 'areas'];
""", 1),
            ("        var p = ev.point, hit;\n", "        var p = ev.point, hit, dots = 99;\n        if (look && look.sky(p)) return;          // looking around: a tap on the sky is no spot\n", 1),
            ("{ layers: [id] })[0];\n", """{ layers: id === 'hit-lifts' ? ['hit-lifts', 'hit'] : [id] });
          hit = id === 'hit-lifts' ? hit.map(function (f) { return [dotsTo(p, f), f]; }).sort(function (a, b) { return a[0] - b[0]; }).map(function (x, i) { if (!i) dots = x[0]; return x[1]; })[0] : hit[0];
""", 1),
            # A lift's cable hangs beside its line on the ground: it wins, unless a line lies right under the finger
            ("explore.cable(p, ev.lngLat);", "explore.cable(p, ev.lngLat, dots <= 5 ? Math.max(3, dots) : 16);", 1)]


def look_code(app):
    """The files of "Look around", and the hooks for them in the shared code of the ski maps. The camera, dial, round map and compass are the main map's own files."""
    for here, there in (("tools/ski_look.js", "js/look.js"), ("tools/ski_near.js", "js/near.js"), ("tools/ski_look.css", "css/look.css"), *((f"js/{n}.js", f"js/{n}.js") for n in ("stand", "around", "compass", "ironwork"))):
        shutil.copy(os.path.join(ROOT, here), os.path.join(app, there))
    for n, pairs, done in (("explore", LOOK_3D, "function land(times)"), ("map", LOOK_MAP, "window.SkiLook"), ("extras", LOOK_EXTRAS, "contains('standing')")):
        js = read(app, "js", n + ".js")
        fresh = swap(FRESH_PAGE, ("    var me = document", "    var slug = o.base.replace(/^\\/ski\\/|\\/$/g, ''), me = document", 1), ("if (me.busy) {", "if (me.busy || from.value || to.value || document.body.classList.contains('wx-on')) {", 1))
        new = swap(js, *pairs).replace("FRESH_PAGE", fresh) if done not in js else js
        if n == "extras":                                 # one that has an older block gets the newest
            new = re.sub(r"  /\* A newer version of this page:.*?\n  }\)\(\);\n", lambda m: fresh, new, count=1, flags=re.S)
        if new != js:
            write(new, app, "js", n + ".js")


def look(html):
    """Its two files on a page. look.js comes right after cable.js: weather.js puts itself in front of that one."""
    if "/ski/app/js/look.js" in html:
        return html
    html = swap(html, ('<html lang="en"', '<html lang="en" data-code=""', 1))          # the version of the code this page runs: renew() fills it in
    return swap(html, ('<script src="/ski/app/js/cable.js" defer></script>', '<script src="/ski/app/js/cable.js" defer></script>\n<script src="/ski/app/js/look.js" defer></script>', 1),
                ('<link rel="stylesheet" href="/ski/app/css/explore.css">', '<link rel="stylesheet" href="/ski/app/css/explore.css">\n<link rel="stylesheet" href="/ski/app/css/look.css">', 1))


def weather_code():
    """"Watch the weather" (tools/ski_weather.js and .css), with the two shared files it leans on."""
    app = os.path.join(ROOT, "ski", "app")
    for here, there in (("tools/ski_weather.js", "js/weather.js"), ("tools/ski_weather.css", "css/weather.css"), ("tools/ski_cable.js", "js/cable.js"), ("js/snow.js", "js/snow.js")):
        shutil.copy(os.path.join(ROOT, here), os.path.join(app, there))


# The avalanche center that forecasts for a resort's mountains, where we know it. Elsewhere the button leads to avalanche.org, the map of all US centers.
AVALANCHE = {s: url for url, slugs in {
    "https://utahavalanchecenter.org/": "snowbird alta park-city deer-valley powder-mountain snowbasin wasatch-peaks-ranch solitude brighton sundance beaver-mountain nordic-valley",
    "https://www.sawtoothavalanche.com/": "sun-valley-bald-mountain sun-valley-dollar-mountain rotarun soldier-mountain",
    "https://payetteavalanche.org/": "brundage little-ski-hill",
    "https://www.idahopanhandleavalanche.org/": "schweitzer silver-mountain lookout-pass turner-mountain",
    "https://www.flatheadavalanche.org/": "whitefish-mountain",
    "https://missoulaavalanche.org/": "montana-snowbowl",
    "https://www.mtavalanche.com/": "big-sky bridger-bowl",
    "https://bridgertetonavalanchecenter.org/": "jackson-hole grand-targhee",
    "https://avalanche.state.co.us/": "arapahoe-basin beaver-creek breckenridge copper-mountain crested-butte keystone loveland powderhorn purgatory snowmass steamboat telluride vail winter-park wolf-creek silverton eldora sunlight ski-cooper aspen-highlands aspen-mountain monarch",
    "https://www.sierraavalanchecenter.org/": "palisades-tahoe northstar heavenly kirkwood sierra-at-tahoe sugar-bowl bear-valley homewood mt-rose diamond-peak donner-ski-ranch boreal tahoe-donner soda-springs",
    "https://www.esavalanche.org/": "mammoth-mountain june-mountain",
    "https://kachinapeaks.org/": "arizona-snowbowl",
    "https://nwac.us/": "crystal-mountain mission-ridge summit-at-snoqualmie mt-hood-meadows timberline white-pass stevens-pass mt-baker mt-hood-skibowl loup-loup",
    "https://taosavalanchecenter.org/": "taos",
    "https://www.coavalanche.org/": "mt-bachelor",
    "https://wallowaavalanchecenter.org/": "anthony-lakes ferguson-ridge"}.items() for s in slugs.split()}


def weather(html, slug):
    """The weather button and its files on a page. Only for the United States (the National Weather Service covers nothing else): those pages carry the USDA's photo."""
    html = re.sub(r'\n<script src="/ski/app/js/weather.js" defer></script>|\n<link rel="stylesheet" href="/ski/app/css/weather.css">|<button id="go-weather".*?</button>\n?', "", html, flags=re.S)
    if "USDA NAIP" not in html or 'data-rating="eu"' in html:
        return html
    avy = f' data-avalanche="{AVALANCHE[slug]}"' if slug in AVALANCHE else ""
    return swap(html, ('<script src="/ski/app/js/cable.js" defer></script>', '<script src="/ski/app/js/cable.js" defer></script>\n<script src="/ski/app/js/weather.js" defer></script>', 1),
                ('<link rel="stylesheet" href="/ski/app/css/explore.css">', '<link rel="stylesheet" href="/ski/app/css/explore.css">\n<link rel="stylesheet" href="/ski/app/css/weather.css">', 1),
                ('<button id="go-save"', f'<button id="go-weather" type="button" aria-label="Watch the weather"{avy} disabled><svg viewBox="0 0 24 24" aria-hidden="true"><path d="M7 14.5a4 4 0 0 1 .4-8 5.2 5.2 0 0 1 9.9 1.3A3.4 3.4 0 0 1 17.5 14.5M8 18v.01M12 16v.01M12 20.5v.01M16 18v.01"/></svg><span>Weather</span></button>\n<button id="go-save"', 1))


# A new version of a page that is open (28 Dec 2026, after an outside review): the worker asks the page which code it runs. Old code is reloaded once, or the page says that it cannot.
# On the backcountry maps so far. For the ski maps: data-code="" in the page's <html>, FRESH_PAGE in a script of the page (it needs `slug`) and fresh_worker() on the worker, all in one commit.
FRESH_PAGE = """  /* A newer version of this page: its worker asks which code runs here. While <html data-busy> is set (saving, looking around, directions), the reload waits */
  (function () {
    var me = document.documentElement.dataset, sw = navigator.serviceWorker, KEY = 'fresh-' + slug, waiting = false, latest = '', asks = 0;
    function say(words) {
      var p = document.getElementById('older');
      if (!p) { p = document.createElement('p'); p.id = 'older'; p.setAttribute('role', 'alert'); addEventListener('click', function () { setTimeout(place, 50); }); }
      p.textContent = words; place(p);
    }
    function place(p) {          // where it is seen: at the top of an open sheet, or under the red line
      p = p && p.id === 'older' ? p : document.getElementById('older'); if (!p) return; var sheet = document.querySelector('.sheet:not([hidden])'), strip = document.querySelector('.strip');
      if (sheet) { if (sheet.firstChild !== p) sheet.insertBefore(p, sheet.firstChild); } else if (strip) { if (strip.nextSibling !== p) strip.parentNode.insertBefore(p, strip.nextSibling); } else document.body.insertBefore(p, document.body.firstChild);
    }
    function tried(v) { try { if (v) sessionStorage.setItem(KEY, v); return sessionStorage.getItem(KEY); } catch (e) { return v ? null : me.code; } }          // no memory: never reload in a circle
    function newer(words) {          // unless this very page is the newest one: only its copy for no signal is behind then
      var over = false, mine = ++asks, end = setTimeout(done, 10000);
      function done(t) { if (over) return; over = true; clearTimeout(end); if (mine !== asks) return; if (!t || t.indexOf('data-code="' + me.code + '"') < 0) say(words); else { var p = document.getElementById('older'); if (p) p.remove(); } }          // only the last question counts
      fetch('/ski/' + slug, { cache: 'no-store' }).then(function (r) { return r.ok ? r.text() : ''; }).then(done, function () { done(); });
    }
    function renew(code) {
      latest = code; asks++;          // while the page is busy a second new version may come: the last one counts
      if (code === me.code) return;
      if (tried() === code) return newer('A newer version of this map is out, but it could not be loaded. Words and warnings here may be old. Close this page and open it again with a signal.');
      if (me.busy) { say('A newer version of this map is ready. It loads when you are done here.'); if (!waiting) { waiting = true; setTimeout(function () { waiting = false; renew(latest); }, 1000); } return; }
      if (tried(code) !== code) return say('A newer version of this map is ready. Reload this page.');
      say('Loading a newer version of this map.'); location.reload();
    }
    if (!sw || !me.code) return;
    if (tried() === me.code) try { sessionStorage.removeItem(KEY); } catch (e) {}
    sw.addEventListener('message', function (e) { var d = e.data || {}; if (d.fresh !== slug) return; if (e.ports[0]) e.ports[0].postMessage(me.code); renew(d.code); });
    if (sw.startMessages) sw.startMessages();
    function watch(r) {
      if (!r) return;
      function installing() {
        var w = r.installing; if (!w || !r.active) return;
        var slow = setTimeout(no, 60000);
        function no() { newer('A newer version of this map may be out, but it has not loaded. Words and warnings here may be old. Open it with a good signal.'); }
        w.addEventListener('statechange', function () { if (w.state === 'installing') return; clearTimeout(slow); if (w.state === 'redundant') no(); });
      }
      installing(); r.addEventListener('updatefound', installing);
      function ask() {          // a page left open for days asks again when it is looked at. After a reload that brought the old page again it asks its worker too; never otherwise: a page just come from the network may be newer than its worker
        if (document.hidden) return;
        r.update().catch(function () {}); var t = tried(); if (r.active && t && t !== me.code) r.active.postMessage({ which: slug });
      }
      ask();
      document.addEventListener('visibilitychange', ask); addEventListener('online', ask);
    }
    (function find(n) { sw.getRegistration('/ski/' + slug).then(function (r) { if (r && r.scope.slice(-slug.length) === slug) watch(r); else if (n) setTimeout(function () { find(n - 1); }, 1000); }); })(60);
  })();
"""


def fresh_worker(slug):
    """The changes to newest() that go with FRESH_PAGE. A page that does not answer in 4 seconds is from before this: it is reloaded from outside."""
    return [("          .then(function () { return again ? self.clients.matchAll({ type: 'window' }) : []; })\n",
             "          .then(function () { return old.length ? self.clients.matchAll({ type: 'window' }) : []; })\n", 1),
            (f"c.navigate('/ski/{slug}').catch(function () {{}}); }}); }});", "fresh(c); }); });", 1),
            ("        var again = marks.some(function (m) { return !m; });\n", "", 1),
            ("self.addEventListener('install',", f"""var CODE = 'code-000000000000';
// Not waited for: the page's own files are answered only when this worker is done starting
function fresh(c) {{
  var ask = new MessageChannel(), none = setTimeout(function () {{ c.navigate('/ski/{slug}').catch(function () {{}}); }}, 4000);
  ask.port1.onmessage = function () {{ clearTimeout(none); }};
  c.postMessage({{ fresh: '{slug}', code: CODE }}, [ask.port2]);
}}
self.addEventListener('message', function (ev) {{ if (ev.data && ev.data.which === '{slug}' && ev.source) ev.source.postMessage({{ fresh: '{slug}', code: CODE }}); }});
self.addEventListener('install',""", 1)]


def code_of(slug, sw):
    """One version of everything the page runs, written into the page (data-code) and its worker (CODE)."""
    page, h = os.path.join(ROOT, "ski", slug, "index.html"), hashlib.sha256()
    html = re.sub(r' data-code="[^"]*"', ' data-code=""', read(page), count=1)
    for u in json.loads(re.search(r"FILES = (\[.*?\]);", sw, re.S)[1]):
        if u != f"/ski/{slug}/":
            with open(os.path.join(ROOT, u.replace("%20", " ").lstrip("/")), "rb") as f:
                h.update(u.encode() + f.read())
    code = "code-" + hashlib.sha256(h.digest() + html.encode()).hexdigest()[:12]
    write(html.replace(' data-code=""', f' data-code="{code}"', 1), page)
    return re.sub(r"var CODE = 'code-[0-9a-f]{12}';", f"var CODE = '{code}';", sw, count=1)


# Files that a script loads, so that no page names them: every ski area's worker keeps them (not the backcountry maps'). Only files that are there: one that is missing would stop the whole worker.
EXTRA = ("/ski/app/css/look.css", *(f"/ski/app/js/{n}.js" for n in ("look", "stand", "around", "compass", "ironwork")))


# Pages that open on the person using them (tools/ski_near.js; asked for by the owner for Bogus Basin, 31 Dec 2026)
NEAR = ("bogus-basin",)


def near(slug):
    """Puts the script on the pages in NEAR, takes it off every other."""
    page = os.path.join(ROOT, "ski", slug, "index.html")
    html = read(page).replace('\n<script src="/ski/app/js/near.js" defer></script>', "")
    if slug in NEAR:
        shutil.copy(os.path.join(ROOT, "tools", "ski_near.js"), os.path.join(ROOT, "ski", "app", "js", "near.js"))
        html = swap(html, ('<script src="/ski/app/js/map.js" defer></script>', '<script src="/ski/app/js/map.js" defer></script>\n<script src="/ski/app/js/near.js" defer></script>', 1))
    write(html, page)


def renew(slug):
    """A new version for a page's worker when any file it keeps has changed: the shared code changes for all of them at once."""
    near(slug)
    path = os.path.join(ROOT, "ski", f"{slug}-sw.js")
    sw = re.sub(rf"'shell-{slug}-[0-9a-f]{{12}}'", f"'shell-{slug}-VERSION'", read(path), count=1)
    sw = newest(sw, slug)
    files = json.loads(re.search(r"FILES = (\[.*?\]);", sw, re.S)[1])
    new = [u for u in ("/ski/app/css/weather.css", "/ski/app/js/weather.js", "/ski/app/js/near.js") if u not in files and u in read(ROOT, "ski", slug, "index.html")]
    new += [u for u in EXTRA if u not in files and slug in published()]
    if new:
        files = sorted(files + new)
        sw = re.sub(r"FILES = \[.*?\];", lambda m: f"FILES = {json.dumps(files)};", sw, count=1, flags=re.S)
    if slug in published():
        if "var CODE = 'code-" not in sw:
            sw = swap(sw, *fresh_worker(slug))
        else:                                             # an older block: the newest in its place
            sw = re.sub(r"var CODE = 'code-[0-9a-f]{12}';.*?self\.addEventListener\('install',", lambda m: fresh_worker(slug)[-1][1], sw, count=1, flags=re.S)
    if "var CODE = 'code-" in sw:
        sw = code_of(slug, sw)
    h = hashlib.sha256()
    for u in files:
        with open(os.path.join(ROOT, u.replace("%20", " ").lstrip("/") + ("index.html" if u.endswith("/") else "")), "rb") as f:
            h.update(u.encode() + f.read())
    h.update(sw.encode())
    write(swap(sw, ("VERSION'", h.hexdigest()[:12] + "'", 1)), path)


def pages():
    """Every 3D map in ski/: the ski areas and the backcountry maps (tools/import_backcountry.py)."""
    return sorted(d for d in os.listdir(os.path.join(ROOT, "ski")) if os.path.exists(os.path.join(ROOT, "ski", d, "index.html")))


def published():
    """The ski areas only: a backcountry map has no runs, stations, chairs, summit list or patrol."""
    return [d for d in pages() if 'class="mapview x3d bc"' not in read(ROOT, "ski", d, "index.html")]


def chair_svg(n):
    w = 13 * n + 11
    riders = "".join(f'<circle cx="{12 + 13 * i}" cy="16" r="3.9"/><rect x="{7.5 + 13 * i}" y="20.8" width="9" height="10" rx="3"/>' for i in range(n))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} 40" width="{w}" height="40">'
            f'<rect x="1.25" y="1.25" width="{w - 2.5}" height="37.5" rx="6" fill="#fff" stroke="#d5101f" stroke-width="2.5"/>'
            f'<path d="M{w / 2} 2v7M5 32V9h{w - 10}v23z" fill="none" stroke="#d5101f" stroke-width="2.4"/><g fill="#18222b">{riders}</g></svg>\n')


KEY_ARROWS = "\n.sw{overflow:visible}.arr{stroke-width:2.6;paint-order:stroke;filter:drop-shadow(0 0 .7px #111) drop-shadow(0 0 .5px #111)}\n"
# The way out of the 3D map: a real button, not small print (asked for by the owner, 26 Dec 2026)
OLD_BACK_LINK = '.x3d h1{position:relative}.x3d h1 a::after{content:"";position:absolute;inset:-6px -16px -6px -12px}\n'
BACK_LINK = (".x3d .top h1{display:flex;align-items:center;gap:12px;min-width:0}"
             ".x3d .top h1 a{display:inline-flex;align-items:center;gap:8px;flex:none;min-height:46px;padding:0 18px;border-radius:23px;background:#fffcf4;color:#1f3a2b;"
             "font-size:16px;font-weight:700;line-height:1;white-space:nowrap;opacity:1}.x3d .top h1 a:hover{background:#fff}.x3d .top h1 a svg{flex:none}.x3d .top h1 a i{font-style:normal}"
             ".x3d .top h1 span{min-width:0;overflow:hidden;text-overflow:ellipsis}"
             "@media (max-width:560px){.x3d .top h1 a{padding:0 14px}.x3d .top h1 a i{display:none}.x3d .top h1 span{font-size:16px;line-height:1.15;white-space:normal}}\n")


STEEP_KEY = (("10 to 20°", "10 to 19°"), ("20 to 30°", "20 to 29°"), ("30° +", "30° and over"))          # each number in one line only; the bubble cuts to whole degrees


GULLIES = "1st to 6th Gully are single lines on OpenStreetMap. The resort's list only has The Gullies and Little Gullies. They are dashed, and Directions do not use them."


def way_out(html, slug):
    """The button that leaves the 3D map, at the top left of every ski page, and the link to every source after its credits."""
    if "/sources#3d-ski-maps" not in html:
        html, n = re.subn(r'(Meta and World Resources Institute</a>.*?)</p>', r'\1 <a href="/sources#3d-ski-maps">All sources</a>.</p>', html, count=1, flags=re.S)
        if not n:
            print(f"{slug}: no credits found, so no link to /sources was added: look at the page")
    for old, new in STEEP_KEY:
        html = html.replace(old, new)
    html = on_list(html)
    runs = os.path.join(ROOT, "ski", slug, "data", "runs.geojson")
    if os.path.exists(runs) and any(not f["properties"].get("on_resort_map") for f in json.loads(read(runs))["features"]):      # the total has only the resort's own runs
        html = html.replace("measured along the lines on this map.", "measured along the lines on this map, without the dashed ones.")
    spots = os.path.join(ROOT, "ski", slug, "data", "places.geojson")
    if os.path.exists(spots):                        # the description, which search engines show, names only what the map has
        have = [f["properties"] for f in json.loads(read(spots))["features"]]
        words = ["runs", "lifts"] + [w for w, k in (("food", "food"), ("restrooms", "restrooms")) if any(p.get(k) for p in have)]
        html = html.replace(": runs, lifts, food, restrooms and directions.", ": " + ", ".join(words) + " and directions.", 1)
    if slug == "big-sky":                            # its list has these two groups; no source says which line belongs to which
        html = html.replace("1st Gully, 2nd Gully, 3rd Gully, 4th Gully, 5th Gully, 6th Gully, ", "", 1)
        if GULLIES not in html:
            html = swap(html, ("What this map is missing</h2><ul>", f"What this map is missing</h2><ul><li>{GULLIES}</li>", 1))
    return re.sub(r'<h1><a href="/map#go=%s"[^>]*>.*?</a>' % slug, f'<h1><a href="/map#go={slug}" aria-label="Exit the 3D map, back to the Trailcheat map">'
                  '<svg width="16" height="16" viewBox="0 0 16 16" aria-hidden="true"><path d="M2 2l12 12M14 2L2 14" stroke="currentColor" stroke-width="2.6" stroke-linecap="round"/></svg>'
                  '<b>Exit<i> 3D map</i></b></a>', html, count=1, flags=re.S)


def swap(text, *pairs):
    for old, new, least in pairs:
        if text.count(old) < least:
            raise SystemExit(f"expected {least} of {old!r}, found {text.count(old)}: the ski page has changed, look before importing")
        text = text.replace(old, new)
    return text


def read(*p):
    with open(os.path.join(*p), encoding="utf-8") as f:
        return f.read()


def write(text, *p):
    os.makedirs(os.path.dirname(os.path.join(*p)), exist_ok=True)
    with open(os.path.join(*p), "w", encoding="utf-8") as f:
        f.write(text)


def lines(slug, name, area=None):
    """The runs and lifts of ski/<slug> for the main map: into the area most of its runs are in, beside any other resort there."""
    def features(n):
        return json.loads(read(ROOT, "ski", slug, "data", n + ".geojson"))["features"]
    runs = [f for f in features("runs") if f["properties"]["on_resort_map"]]
    def held(d):                                     # how many runs start in this area: a resort can lie across a border
        return sum(d["box"][0] <= x < d["box"][2] and d["box"][1] <= y < d["box"][3] for x, y in (f["geometry"]["coordinates"][0][:2] for f in runs))
    count = {k: held(d) for k, d in areas.AREAS.items()}
    area = area or (max(count, key=count.get) if any(count.values()) else None)
    for n, feats, props in (("ski_runs", runs, ("name", "color", "drop_ft", "length_ft")), ("ski_lifts", features("lifts"), ("name", "type"))) if area else ():
        path = os.path.join(ROOT, "data", *([] if area == "granite" else [area]), n + ".geojson")
        old = json.loads(read(path))["features"] if os.path.exists(path) else []
        new = [{"type": "Feature", "properties": {**{p: f["properties"][p] for p in props if f["properties"].get(p)}, "resort": name},
                "geometry": {"type": f["geometry"]["type"], "coordinates": [c[:2] for c in f["geometry"]["coordinates"]]}} for f in feats]
        write(json.dumps({"type": "FeatureCollection", "features": [f for f in old if f["properties"]["resort"] != name] + new}), path)
    return area


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("source", nargs="?")
    ap.add_argument("--osm", help="the resort's OpenStreetMap file, if it is not in the ski project")
    ap.add_argument("--towers", action="store_true", help="no import: give the pages already here their real lift towers and the newest cable code")
    ap.add_argument("--near", action="store_true", help="no import: give the pages in NEAR the newest tools/ski_near.js")
    ap.add_argument("--weather", action="store_true", help="no import: give the pages already here the newest weather view")
    ap.add_argument("--look", action="store_true", help="no import: give the pages already here the newest 'Look around' (after a change to tools/ski_look.*, js/stand.js, js/around.js, js/compass.js or js/ironwork.js)")
    ap.add_argument("--lines", metavar="SLUG", help="no import: only put the runs and lifts of a page already here on the main map (its area came later)")
    ap.add_argument("--pdf")
    ap.add_argument("--mb", type=int)
    ap.add_argument("--area", help="the map area the resort will be in, when tools/areas.py does not list it yet")
    ap.add_argument("--store", action="store_true", help="the big files go to the storage, not into the repository")
    a = ap.parse_args()
    if a.look:
        shutil.copy(os.path.join(ROOT, "tools", "ski_cable.js"), os.path.join(ROOT, "ski", "app", "js", "cable.js"))
        look_code(os.path.join(ROOT, "ski", "app"))
        for d in published():
            page = os.path.join(ROOT, "ski", d, "index.html")
            write(look(read(page)), page)
        for d in pages():
            renew(d)
        return
    if a.near:
        for d in NEAR:
            renew(d)
        return
    if a.weather:
        weather_code()
        for d in published():
            page = os.path.join(ROOT, "ski", d, "index.html")
            write(weather(read(page), d), page)
        for d in pages():                                # the backcountry maps too: they keep the shared code
            renew(d)
        return
    if a.towers:
        weather_code()
        shutil.copy(os.path.join(ROOT, "tools", "ski_cable.js"), os.path.join(ROOT, "ski", "app", "js", "cable.js"))
        js = os.path.join(ROOT, "ski", "app", "js", "map.js")
        write(arrow_lines(read(js)), js)
        labels(os.path.join(ROOT, "ski", "app"))
        look_code(os.path.join(ROOT, "ski", "app"))
        css = os.path.join(ROOT, "ski", "app", "css", "site.css")
        write(re.sub(r"\n(?:%s|\.x3d \.top h1\{display:flex[^\n]*\n)" % re.escape(OLD_BACK_LINK), lambda m: "\n" + BACK_LINK, read(css), count=1), css)
        for d in published():
            page = os.path.join(ROOT, "ski", d, "index.html")
            write(weather(way_out(read(page), d), d), page)
            towers(d, None)
            corrections(d)
            joins(d)
            no_way(d)
            slopes(d)
        for d in pages():
            renew(d)
        return
    if a.lines:
        name = unescape(re.search(r"</a><span>([^<]+)</span></h1>", read(ROOT, "ski", a.lines, "index.html")).group(1))
        area = lines(a.lines, name, a.area)
        slopes(a.lines)
        print(f"next: AREA={area} python3 tools/build_layers.py" if area else "no map area holds this resort yet")
        return
    src = a.source
    if not src:
        ap.error("say which finished page to bring in")
    html = read(src, "index.html")
    slug = re.search(r'data-base="/([a-z0-9-]+)/"', html).group(1)
    name = unescape(re.search(r"</a><span>([^<]+)</span></h1>", html).group(1))          # Devil's Head: plain text, not HTML
    if read(src, "vendor/maplibre-gl/maplibre-gl.js") != read(ROOT, "vendor/maplibre-gl/maplibre-gl.js"):
        raise SystemExit("the ski page uses another MapLibre than this site: its 3D camera needs the very same version")
    app, out, at = os.path.join(ROOT, "ski", "app"), os.path.join(ROOT, "ski", slug), f"/ski/{slug}/"

    def newest_js(n):                                # the ski project's own copy: a finished map keeps the code of the day it was made
        own = os.path.join(src, "..", "..", "site", "js")
        return read(own if os.path.exists(os.path.join(own, n)) else os.path.join(src, "js"), n)
    # Every change is made before anything is deleted: a line that is no longer there stops the tool, and must not leave ski/app half empty
    code = {"route.js": swap(newest_js("route.js"), *LONGEST),
            "extras.js": swap(newest_js("extras.js"), ("'/img/'", "'/ski/app/img/'", 1), *FAR_SAVE),
            "explore.js": swap(newest_js("explore.js"), ("'/img/'", "'/ski/app/img/'", 2), *ARROWS_3D, *LIFTS_3D, *FAR_3D, *FACTS, *DEPTH, *HOME_3D),
            "map.js": arrow_lines(swap(newest_js("map.js"), ("'/img/'", "'/ski/app/img/'", 1), ("'/vendor/fonts/", "'/ski/app/fonts/", 1), *ARROWS, *LIFTS, *CHAIRS, *FAR_MAP, *BUBBLE))}
    # Code and signs, shared by all ski maps
    shutil.rmtree(app, ignore_errors=True)
    shutil.copytree(os.path.join(src, "css"), os.path.join(app, "css"))
    shutil.copytree(os.path.join(src, "vendor", "fonts"), os.path.join(app, "fonts"))
    shutil.copytree(os.path.join(src, "img"), os.path.join(app, "img"), ignore=shutil.ignore_patterns("favicon.svg", "icon-*"))
    write(read(src, "js/words.js"), app, "js/words.js")
    for n, t in code.items():
        write(t, app, "js/" + n)
    write(read(app, "css/site.css") + KEY_ARROWS + BACK_LINK, app, "css/site.css")
    labels(app)
    shutil.copy(os.path.join(ROOT, "tools", "ski_cable.js"), os.path.join(app, "js", "cable.js"))
    shutil.copy(os.path.join(ROOT, "js", "snow.js"), os.path.join(app, "js", "snow.js"))
    weather_code()
    look_code(app)
    for n in (1, 2, 3, 4, 6, 8):
        write(chair_svg(n), app, "img", f"lift-{n}.svg")
    # The worker's own name and reach. Its script sits beside the folder, so that it also covers the address without a last slash.
    write("/* Starts the part of a ski map that works with no signal. The page says which one. */\n"
          "(function () {\n  'use strict';\n  if (!('serviceWorker' in navigator)) return;\n"
          "  var at = document.getElementById('map').getAttribute('data-base').replace(/\\/$/, '');\n"
          "  addEventListener('load', function () {\n"
          "    navigator.serviceWorker.register(at + '-sw.js', { scope: at }).catch(function (e) { console.error(e); });\n  });\n})();\n",
          app, "js/app.js")

    # The page
    if a.pdf and not re.search(r"\.pdf", html):          # a page built without its PDF: the same two buttons as a page built with it
        if not a.mb:
            raise SystemExit("say how big the PDF is: --mb 23")
        link = f'<a class="btn main pdf" href="{a.pdf}" target="_blank" rel="noopener">PDF map ({a.mb} MB)</a>'
        html = swap(html, ('<div id="lists">', f'<div id="lists"><div class="two">{link}</div>', 1))
        at_end = html.index("\n</aside>") + 1          # the panel about saving the map
        html = html[:at_end] + f"<h2>Or keep the PDF</h2><p>One large map with a legend. It opens in any PDF reader.</p>{link}" + html[at_end:]
    if a.pdf:
        html = re.sub(r'href="[^"]+\.pdf"', f'href="{a.pdf}"', html)
    else:
        html = re.sub(r"<h2>Or keep the PDF</h2><p>[^<]*</p>", "", html)
        html = re.sub(r'<a class="btn main pdf"[^>]*>[^<]*</a>', "", html)
        if re.search(r"pdf", html, re.I):
            raise SystemExit("the page still speaks of a PDF")
    html = dashed(swap(html, *LIFTS_KEY), json.loads(read(src, slug, "data", "runs.geojson"))["features"] + json.loads(read(src, slug, "data", "areas.geojson"))["features"])
    first = []                                       # the key's chairs: each drawn as wide as it seats (chair_svg)
    def chair(m):
        first.append(1)
        return f'lift-{m[1]}.svg" alt="" width="{13 * int(m[1]) + 11}" height="40">Chair for {m[1]}' + (": count the riders" if len(first) == 1 else "")
    html = re.sub(r'lift-(\d)\.svg" alt="" width="22" height="22">\d-person chair', chair, html)
    if not first and any("chair" in str(f["properties"].get("type")) for f in json.loads(read(src, slug, "data", "lifts.geojson"))["features"]):      # a small hill may have tows only
        raise SystemExit("no chairlift in the page's key: its wording has changed")
    if slug in SNOTEL:
        html = swap(html, ('<script src="/js/cable.js" defer></script>', '<script src="/js/snow.js" defer></script>\n<script src="/js/cable.js" defer></script>', 1),
                    ('<div id="lists">', '<div id="lists"><p class="fine" data-snotel="%s" data-zone="%d" data-place="%s" hidden></p>' % SNOTEL[slug], 1))
    html = swap(html, (f'data-base="/{slug}/"', f'data-base="{at}"', 1), ('"/img/favicon.svg"', '"/favicon.svg"', 1),
                ('"/img/icon-180.png"', '"/icons/icon-180.png"', 1), ('"/manifest.webmanifest"', f'"{at}manifest.webmanifest"', 1),
                ('"/css/', '"/ski/app/css/', 2), ('"/js/', '"/ski/app/js/', 6), ('"/img/', '"/ski/app/img/', 1),
                ('<a href="https://awesome-ski-maps.vercel.app/">Awesome Ski Maps</a>', f'<a href="/map#go={slug}">‹ Trailcheat map</a>', 1),
                ('<meta name="robots" content="noindex">\n', "", 1), ('d="M36 8 25 3l3 5-3 5z"', 'd="M42 8 22 0l5 8-5 8z"', 1))
    done = until_done(out)
    shutil.rmtree(out, ignore_errors=True)
    for k in ("data", "dem", "photo", "topo"):
        shutil.copytree(os.path.join(src, slug, k), os.path.join(out, k))
    towers(slug, a.osm)
    corrections(slug)
    pack = json.loads(read(src, slug, "pack.json"))
    pack["files"] = ["/ski" + f for f in pack["files"]]
    if a.store:
        big = [n for n in storage.files_in(out) if n.split("/")[0] != "data" or n.split("/")[1] in BIG]
        far = storage.stage(out, big, "ski", slug)
        # Buildings are saved with the photo here, not kept at every visit: up to 21 MB
        pack = {"v": far.split("/")[2], "bytes": 0, "files": pack["files"] + [f"{at}data/buildings.geojson"]}
        lost = {f[len(at):] for f in pack["files"]} - set(big)
        if lost:
            raise SystemExit(f"to be saved, but not among the stored files: {sorted(lost)[:5]}")
        pack["bytes"] = sum(os.path.getsize(os.path.join(out, f[len(at):])) for f in pack["files"])
        for n in big:
            os.remove(os.path.join(out, n))
        for k in ("dem", "photo", "topo"):
            shutil.rmtree(os.path.join(out, k))
        html = swap(html, (f'data-base="{at}"', f'data-base="{at}" data-files="{far}"', 1),
                    ('<script src="/ski/app/js/words.js" defer></script>', '<script src="/js/storage.js" defer></script>\n<script src="/ski/app/js/words.js" defer></script>', 1))
    write(look(weather(way_out(html, slug), slug)), out, "index.html")
    stretch(slug)                                    # its note, now that the page is here
    corrections(slug)                                # and the names in its words
    joins(slug)
    no_way(slug)
    write(json.dumps({"name": f"{name} ski map, Trailcheat", "short_name": name, "start_url": at, "scope": f"/ski/{slug}", "display": "standalone",
                      "background_color": "#1f3a2b", "theme_color": "#1f3a2b",
                      "icons": [{"src": f"/icons/icon-{n}.png", "sizes": f"{n}x{n}", "type": "image/png"} for n in (192, 512)]}, indent=1),
          out, "manifest.webmanifest")
    write(json.dumps(pack, separators=(",", ":")), out, "pack.json")

    # The worker: what it always keeps, and a version that changes when any of it does
    keep = [at, at + "manifest.webmanifest", "/favicon.svg", "/icons/icon-180.png", "/icons/icon-192.png", "/icons/icon-512.png",
            "/vendor/maplibre-gl/maplibre-gl.js", "/vendor/maplibre-gl/maplibre-gl.css"] + ["/js/storage.js"] * a.store
    for top in (app, os.path.join(out, "data")):
        for folder, _, names in os.walk(top):
            keep += ["/" + os.path.relpath(os.path.join(folder, n), ROOT).replace(os.sep, "/").replace(" ", "%20")
                     for n in names if n not in ("ground.geojson", "trees.bin", ".DS_Store")]
    keep = sorted(keep)
    write(worker(read(src, "sw.js"), slug, keep, a.store), ROOT, "ski", f"{slug}-sw.js")
    done()

    for d in pages():
        renew(d)

    area = lines(slug, name, a.area)

    if area:
        slopes(slug)

    # Every script and style a ski page asks for must be here: also in the pages brought in before, which share the code
    for d in sorted(os.listdir(os.path.join(ROOT, "ski"))):
        if os.path.exists(os.path.join(ROOT, "ski", d, "index.html")):
            for u in re.findall(r'(?:src|href)="(/ski/app/[^"]+|/vendor/[^"]+|/js/[^"]+)"', read(ROOT, "ski", d, "index.html")):
                if not os.path.exists(os.path.join(ROOT, u.lstrip("/"))):
                    raise SystemExit(f"{u} is missing: ski/{d} needs it")

    # Nothing private, nothing left pointing at the old addresses
    size = 0
    for folder, _, names in os.walk(os.path.join(ROOT, "ski")):
        for n in names:
            p = os.path.join(folder, n)
            size += os.path.getsize(p)
            if n == ".DS_Store" or n.endswith((".pdf", ".md", ".py")):
                raise SystemExit("should not be here: " + p)
            if n.endswith((".html", ".js", ".css", ".json", ".geojson", ".webmanifest", ".svg")):
                hit = PRIVATE.search(read(p))
                if hit:
                    raise SystemExit(f"{hit.group()!r} in {p}")
                old = re.search(r"""["'(]/(img|css|js(?!/storage\.js)|%s|vendor/fonts)/""" % slug, read(p))
                if old:
                    raise SystemExit(f"old address {old.group()!r} in {p}")
    print(f"next: AREA={area} python3 tools/build_layers.py" if area else "no map area holds this resort yet: page and badge only")
    print(f"{name}: ski/{slug}, {size / 1e6:.0f} MB with the shared code, {len(keep)} files always kept, {'with' if a.pdf else 'no'} PDF")


if __name__ == "__main__":
    main()
