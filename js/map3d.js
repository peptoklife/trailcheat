/* Trailcheat: the 3D view. A button under the zoom buttons turns the hills on and off.
   Off by default, and no elevation is asked for until it is switched on. Heights are drawn taller than they are
   on purpose, with a relief slider in 3D and true scale in Look around. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map || !window.maplibregl) return;
  var map = B.map;
  function $(id) { return document.getElementById(id); }

  // (in Switzerland from the EU's 30 m model, so less exact)
  // Terrain Tiles on AWS Open Data (Mapzen): here they are made from USGS 3DEP elevations, about 10 m apart.
  // Finer tiles than zoom 13 exist but add no real detail here, only downloads.
  var DEM = 'https://s3.amazonaws.com/elevation-tiles-prod/terrarium/{z}/{x}/{y}.png';
  var CREDIT = 'Heights: USGS 3DEP, <a href="https://registry.opendata.aws/terrain-tiles/">Mapzen</a> (<a href="/sources#terrain" target="_blank">all credits</a>)';
  var DEFAULT_RELIEF = 3, relief = DEFAULT_RELIEF;
  var TILT = 58, MAX_TILT = 60;

  // Marks our own movements, so that "My location" keeps following (MapLibre takes any other move for the visitor's).
  var QUIET = { geolocateSource: true };
  var standing = false;       // js/stand.js has the camera
  var LEAST = 7;              // zoom: farther out MapLibre asks for no heights (the 'dem' source starts at 6, and the ground is made from tiles one step coarser than the map)
  var on = false, lost = false, tilting = false, waiting = false, gotSome = false, errors = 0, timer = null;

  // ---- The button, and the words that say heights are exaggerated. js/compass.js has the way back to north.
  function Buttons() {}
  Buttons.prototype.onAdd = function () {
    var box = this.box = document.createElement('div');
    box.className = 'maplibregl-ctrl view3d';
    this.b3d = button('3D', 'Show the hills in 3D');
    this.b3d.id = 'view3d';
    this.b3d.setAttribute('aria-pressed', 'false');
    box.appendChild(this.b3d);
    return box;
  };
  Buttons.prototype.onRemove = function () { this.box.remove(); };
  function button(text, name) {
    var b = document.createElement('button');
    b.type = 'button';
    b.textContent = text;
    b.title = name;
    b.setAttribute('aria-label', name);
    return b;
  }
  var ui = new Buttons();
  map.addControl(ui, 'top-right');
  var note = document.createElement('div');
  note.id = 'view3d-note';
  note.className = 'view3d-note';
  note.hidden = true;
  var slider = document.createElement('input');
  slider.type = 'range';
  slider.min = '1';
  slider.max = '6';
  slider.step = '0.5';
  slider.setAttribute('aria-label', 'Terrain relief');
  var readout = document.createElement('span');
  var extra = document.createElement('span'), also = '';
  var stops = [1, 3, 6];
  var presets = stops.map(function (value) {
    var b = button(value + '×', value === 1 ? '1× true scale' : value === 6 ? '6× strong exaggeration' : '3× relief');
    b.addEventListener('click', function () { setRelief(value); });
    return b;
  });
  var bar = document.createElement('div');
  bar.className = 'relief-bar';
  bar.append(readout, slider, ...presets);
  note.append(bar, extra);
  map.getContainer().appendChild(note);
  function tell() {
    if (lost) return;
    slider.value = relief;
    readout.textContent = 'Relief ' + relief + '×';
    slider.setAttribute('aria-valuetext', relief === 1 ? '1×, true scale' : relief + '×, exaggerated');
    presets.forEach(function (b, i) { b.setAttribute('aria-pressed', String(stops[i] === relief)); });
    extra.textContent = also;
    extra.hidden = !also;
  }
  function setRelief(value) {
    if (!on || standing || lost || relief === value) return;
    // MapLibre 4.7.1 makes a new terrain and new GPU textures on every setTerrain call.
    // Keep the existing tiles during a drag and update the camera just as setTerrain does.
    var terrain = map.terrain, camera = map.transform;
    terrain.exaggeration = terrain.options.exaggeration = value;
    camera.minElevationForCurrentTile = terrain.getMinTileElevationForLngLatZoom(camera.center, camera.tileZoom);
    camera.elevation = terrain.getElevationForLngLatZoom(camera.center, camera.tileZoom);
    map.fire('terrain', { terrain: terrain.options });
    map.triggerRepaint();
    relief = value;
    tell();
    changed();
  }
  slider.addEventListener('input', function () { setRelief(slider.valueAsNumber); });
  // A drag on the slider must not start a map gesture or move the map with an arrow key.
  ['pointerdown', 'mousedown', 'touchstart', 'dblclick', 'keydown'].forEach(function (type) {
    bar.addEventListener(type, function (event) { event.stopPropagation(); });
  });
  tell();

  // For the compass button: north up again, and straight down (or tilted again), all without leaving 3D.
  B.view3d = {
    heights: DEM,        // for js/offline.js, which saves them
    on: function () { return on; },
    northUp: function () { map.easeTo({ bearing: 0, duration: 500 }, QUIET); },
    birdsEye: function () {
      if (map.getPitch() < 5) { tilt(); return; }
      tilting = waiting = false;
      map.easeTo({ pitch: 0, bearing: 0, duration: 700 }, QUIET);
    },
    changed: null,
    also: function (words) { also = words; tell(); },      // js/ski3d.js: a word about the trees
    flat: function () { flat(); },
    // For js/stand.js: heights as they are and a level camera while it stands; then as before, or off if 3D was off.
    stand: function (yes, keep) {
      var starting = yes && !on;
      if (yes) {
        if (starting && !turnOn(true)) return false;
        standing = true;
        tilting = waiting = false;
      } else standing = false;
      if (!yes && !keep) { flat(); return true; }
      if (!starting) map.setTerrain({ source: 'dem', exaggeration: yes ? 1 : relief });
      map.setMaxPitch(yes ? 85 : MAX_TILT);
      tell();
      gestures(!yes);
      changed();
      return true;
    }
  };

  // ---- Gestures: turning and tilting belong to 3D only
  function gestures(yes) {
    var w = yes ? 'enable' : 'disable';
    map.dragRotate[w]();
    map.touchPitch[w]();
    map.touchZoomRotate[w + 'Rotation']();
    map.keyboard[w + 'Rotation']();
  }
  gestures(false);

  function show(yes) {
    on = yes;
    ui.b3d.setAttribute('aria-pressed', String(yes));
    ui.b3d.setAttribute('aria-label', yes ? 'Back to the flat map' : 'Show the hills in 3D');
    ui.b3d.textContent = yes ? 'Exit\n3D' : '3D';
    ui.b3d.style.cssText = yes ? 'font-size:13px;line-height:1.15;white-space:pre-line' : '';
    ui.b3d.title = ui.b3d.getAttribute('aria-label');
    note.hidden = !yes && !lost;
    document.documentElement.classList.toggle('in-3d', yes);   // hides the scale bar: near and far differ in a tilted view
    gestures(yes);
    if (map.getLayer('buildings-3d')) map.setLayerZoomRange('buildings-3d', yes ? 13 : 24, 24);
    if (yes) B.fill();                                         // the buildings load with the first look at 3D
    changed();
  }
  function changed() {
    if (B.view3d.changed) B.view3d.changed();
    document.dispatchEvent(new CustomEvent('bcm:view3d'));
    resort();
  }
  // How far a spot is from a ski resort, in degrees of latitude: 0 inside its box, and a hair more the farther from its middle, so that of
  // two neighbours the nearer one wins. The ONE measure for loading js/ski3d.js, for what it draws and for what is saved (js/offline.js).
  B.skiReach = 0.02;                       // about a mile: a resort is seen from there too
  B.skiKeep = 1.6;                         // times that: how far one that is drawn already stays
  B.skiAway = function (s, c) {
    var x = s.box, k = Math.cos(c.lat * Math.PI / 180);
    return Math.hypot(Math.max(0, x[0] - c.lng, c.lng - x[2]) * k, Math.max(0, x[1] - c.lat, c.lat - x[3])) + 1e-3 * Math.hypot((c.lng - (x[0] + x[2]) / 2) * k, c.lat - (x[1] + x[3]) / 2);
  };
  // Can a resort be drawn at any spot of a square, also one that was reached from outside it? Measured without the hair, and at the latitude where a degree is shortest: rather once too often.
  B.skiTouches = function (s, r) {
    var x = s.box, k = Math.cos(Math.max(Math.abs(r[1]), Math.abs(r[3])) * Math.PI / 180);
    return Math.hypot(Math.max(0, x[0] - r[2], r[0] - x[2]) * k, Math.max(0, x[1] - r[3], r[1] - x[3])) < B.skiReach * B.skiKeep;
  };
  // At a ski resort: its lifts, buildings and trees (js/ski3d.js), loaded with the first look there and never without 3D.
  var asked = false, waitingForHeights = false;
  function resort() {
    if (!on || asked || !B.ski || map.getZoom() < 11.8) return;
    var c = map.getCenter();
    if (!B.ski.some(function (s) { return B.skiAway(s, c) < B.skiReach; })) return;
    if (!B.heights) {
      if (waitingForHeights || !B.loadTools) return;
      waitingForHeights = true;
      B.loadTools().then(function () {
        waitingForHeights = false;
        if (B.heights) resort();                    // check the current view again
      });
      return;
    }
    asked = true;
    var s = document.createElement('script');
    s.src = 'js/ski3d.js';
    s.onerror = function () { asked = false; s.remove(); };      // 3D works without it; asked for again at the next move
    document.head.appendChild(s);
  }

  function tooFar() { B.toast('3D needs a closer look. Zoom in, then tap 3D again.'); }
  function turnOn(quiet) {
    if (!quiet && map.getZoom() < LEAST) { tooFar(); return false; }       // out there only with the radar on
    try {
      if (!map.getSource('dem')) {
        // Two copies on purpose: MapLibre draws poorly when shading and terrain share one source.
        ['dem', 'dem-shade'].forEach(function (id) {
          map.addSource(id, { type: 'raster-dem', tiles: [DEM], encoding: 'terrarium', tileSize: 256, minzoom: 6, maxzoom: 13,
            attribution: B.region().id === 'CH' ? CREDIT.replace('USGS 3DEP', 'Copernicus EU-DEM (European Union)') : B.region().id === 'ON' ? CREDIT.replace('USGS 3DEP', 'Natural Resources Canada CDEM') : CREDIT });
        });
      }
      if (!map.getLayer('hillshade')) {
        map.addLayer({ id: 'hillshade', type: 'hillshade', source: 'dem-shade', paint: {
          'hillshade-exaggeration': 0.3, 'hillshade-shadow-color': '#1d2a22', 'hillshade-highlight-color': '#fffbe8',
          'hillshade-accent-color': '#1d2a22' } }, map.getLayer('land-fill') ? 'land-fill' : undefined);
      }
      relief = DEFAULT_RELIEF;
      // Look around starts at true scale. Avoid creating a second terrain just to change its height.
      map.setTerrain({ source: 'dem', exaggeration: quiet ? 1 : relief });
      tell();
    } catch (e) {
      if (window.console) console.warn(e);
      flat();
      B.toast(map.isStyleLoaded() ? 'This device cannot show the map in 3D. The flat map still works.'
        : 'The map is still loading. Try 3D again in a moment.', true);
      return false;
    }
    show(true);
    errors = 0; gotSome = false;
    clearTimeout(timer);
    timer = setTimeout(function () { if (on && !gotSome) giveUp(); }, 20000);
    if (quiet) return true;
    waiting = true;             // the tilt starts once the ground under the middle of the screen has its height
    B.toast(window.matchMedia('(pointer: coarse)').matches ?
      '3D is on. Two fingers: twist to turn, slide up or down to tilt. Compass: tap for north up, double tap to look straight down.' :
      '3D is on. Hold the right mouse button and drag to turn and tilt. Compass: click for north up, double-click to look straight down.');
    return true;
  }

  // MapLibre can finish a move before the heights there have arrived, and then looks at sea level instead of the
  // ground: the hills loom over the camera. Whenever the map is at rest, stand the camera on the real ground.
  function settle() {
    if (!on || standing || map.isMoving()) return;
    var off = map.queryTerrainElevation(map.getCenter());
    if (off && Math.abs(off) > 1) {
      map.transform.elevation += off;     // the same thing MapLibre does when a height tile arrives (version is pinned)
      map.fire('move', QUIET);            // markers and popups follow
      map.triggerRepaint();
    }
    if (waiting && gotSome && (map.transform.elevation || map.isSourceLoaded('dem'))) {       // 0 with everything loaded: the sea
      tilt();
    }
  }
  function tilt() { waiting = false; tilting = true; map.easeTo({ pitch: TILT, duration: 900 }, QUIET); }

  // Back to the plain map. Safe to call at any moment, 3D half on or not on at all.
  function flat() {
    if (standing) { standing = false; B.stand.dropped(); }
    map.setMaxPitch(MAX_TILT);
    also = ''; tell();
    show(false);
    clearTimeout(timer);
    tilting = waiting = false;
    try {
      map.stop();
      if (map.getTerrain()) map.setTerrain(null);
      if (map.getLayer('hillshade')) map.removeLayer('hillshade');
      // Taking the sources out lets the phone have the memory back.
      ['dem', 'dem-shade'].forEach(function (id) { if (map.getSource(id)) map.removeSource(id); });
    } catch (e) { if (window.console) console.warn(e); }
    if (map.getPitch() || map.getBearing()) map.easeTo({ pitch: 0, bearing: 0, duration: 500 }, QUIET);
  }
  function giveUp() {
    var far = !standing && map.getZoom() < LEAST;
    flat();
    if (far) { tooFar(); return; }
    B.toast('The heights for 3D did not load, so this is the flat map. Check your signal and try 3D again.', true);
  }

  // A finger can stop a movement half way: finish the tilt, and never leave a flat map leaning with its gestures locked.
  map.on('moveend', function () {
    resort();
    if (standing) return;
    if (on) {
      if (tilting && map.getPitch() < 15) setTimeout(function () { if (on && !map.isMoving()) tilt(); }, 0);
      tilting = false;
      settle();
    } else if (!on && (map.getPitch() || map.getBearing())) {
      setTimeout(function () { if (!on && !map.isEasing()) map.jumpTo({ pitch: 0, bearing: 0 }, QUIET); }, 0);
    }
  });

  map.on('sourcedata', function (e) { if (e.sourceId === 'dem' && e.tile && e.tile.dem) gotSome = true; });
  map.on('idle', settle);
  map.on('render', function () { if (waiting && gotSome) settle(); });
  map.on('error', function (e) {
    if (!on || !e || (e.sourceId !== 'dem' && e.sourceId !== 'dem-shade')) return;
    if (++errors >= 4 && !gotSome) giveUp();
  });
  // The phone took the graphics away (usually out of memory). MapLibre 4.7.1 stays blank after that, flat or not, so
  // the page starts again with the flat map. Not while a track is being recorded: a reload would stop it.
  var LOST = '#3d-off';
  function recording() { return !$('track-bar').hidden && $('track-stop').textContent === 'Stop'; }
  map.on('webglcontextlost', function () {
    if (!on) return;
    clearTimeout(timer);
    if (recording()) {
      lost = true;
      note.classList.add('lost');            // shown in the standing view too, and when 3D has ended: the map stays blank until the page is loaded again
      note.hidden = false;
      var words = function () { var w = '3D ran out of memory. ' + (recording() ? 'Your track is still recording. Stop it, then reload' : 'Reload') + ' the page.'; if (note.textContent !== w) note.textContent = w; };
      words();
      new MutationObserver(words).observe($('track-bar'), { attributes: true, childList: true, characterData: true, subtree: true });
      return;
    }
    try { window.history.replaceState(null, '', LOST); } catch (e) { /* the message is lost, the map is not */ }
    window.location.reload();
  });
  if (window.location.hash === LOST) {
    window.history.replaceState(null, '', window.location.pathname + window.location.search);
    B.toast('This device ran short of memory for 3D, so the flat map is back.', true);
  }

  map.setMaxPitch(MAX_TILT);
  ui.b3d.addEventListener('click', function () { if (on) flat(); else turnOn(); });
})();
