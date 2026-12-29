/* Trailcheat: the compass button. In 3D: a tap turns the map north up, a double tap looks straight down (and
   a second double tap tilts again). On the flat map, on phones and tablets: a tap shows which way the device faces.
   The map never turns with the phone. Phones measure from magnetic north, up to 15 degrees off, so the reading is
   corrected to true north for the spot on the map. Everything is worked out on the device; nothing is sent. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map || !window.maplibregl) return;
  var SENSOR = !!window.DeviceOrientationEvent && navigator.maxTouchPoints > 0;
  var map = B.map, geo = B.geo, RAD = Math.PI / 180;
  var NAMES = ['N', 'NE', 'E', 'SE', 'S', 'SW', 'W', 'NW'];
  var on = false, got = false, smooth = null, here = null, frame = 0, timer = null, poor = false, told = false;

  // Magnetic north to true north, degrees east (minus: west). A curve through NOAA's World Magnetic Model 2025 for the whole country but
  // Alaska and Hawaii: 24 to 50 N, 125.5 to 66 W, 2025 to 2029, within 0.1 degree of the model there (fitted 26 Dec 2026: + 13 in
  // Oregon, + 7 in the Black Hills, - 14 in New Hampshire). Work it out again when the 2030 model is out.
  var CURVE = [2.0121, -0.045016, -6.6585, -0.053122, -1.0867, -0.64138, -0.083678, -0.11717, 0.071197, 0.27413, -0.001813, -0.053659, -0.030507, 0.085682,
    0.054541, -0.0025021, -0.0083359, 0.0034778, 0.0031389, -0.0017568, -0.0058172, -0.0013436, 0.00077916, 0.00059432, 0.003491, 0.00047292, -0.0029137, -0.0018233];
  function declination(lat, lng) {
    // Outside the box it was fitted for, a curve runs off to any number: a visitor farther away gets the value at the edge of the box, which is a few degrees off at most nearby.
    if (lng > -30) {                 // Switzerland, 45.6 to 48 N, 5.6 to 10.8 E, 2025 to 2030: within 0.05 degree of the same model
      lat = Math.max(45, Math.min(49, lat)); lng = Math.max(4, Math.min(13, lng));
      var n = lat - 46.8, e = lng - 8.2, d = new Date();
      return 3.624 + 0.04076 * n + 0.22142 * e + 0.009594 * n * e + 0.1232 * (d.getFullYear() + d.getMonth() / 12 - 2027.5);
    }
    lat = Math.max(24, Math.min(57, lat)); lng = Math.max(-125.5, Math.min(-66, lng));
    var a = (lat - 38) / 10, o = (lng + 96) / 10, now = new Date(), t = now.getFullYear() + now.getMonth() / 12 - 2027, sum = 0, k = 0;
    for (var d = 0; d <= 6; d++) for (var i = d; i >= 0; i--) sum += CURVE[k++] * Math.pow(a, i) * Math.pow(o, d - i);
    return sum + t * (-0.06572 + 0.023669 * a + 0.025669 * o + 0.0042154 * a * a + 0.022291 * a * o + 0.0058309 * o * o);
  }

  // ---- The button, the reading beside it, and the arrow on the visitor's dot
  function Control() {}
  Control.prototype.onAdd = function () {
    var box = this.box = document.createElement('div');
    box.className = 'maplibregl-ctrl view3d compass';
    box.innerHTML = '<button type="button" id="compass" aria-pressed="false"><svg viewBox="0 0 32 32" width="34" height="34" aria-hidden="true">' +
      '<circle cx="16" cy="16" r="14" fill="none" stroke="currentColor" stroke-width="1.6"/>' +
      '<path d="M16 3v3M16 26v3M3 16h3M26 16h3" stroke="currentColor" stroke-width="1.6"/>' +
      '<path id="compass-me" d="M16 0 21 7H11z" fill="#1da1f2" stroke="#fff" visibility="hidden"/><g id="compass-needle"><path d="M16 6 20 16h-8z" fill="#d7263d"/><path d="M16 26 12 16h8z" fill="#8a948d"/></g></svg></button>' +
      '<output id="compass-read" hidden></output>';
    return box;
  };
  Control.prototype.onRemove = function () { this.box.remove(); };
  var ui = new Control();
  map.addControl(ui, 'top-right');
  var button = ui.box.querySelector('#compass'), needle = ui.box.querySelector('#compass-needle'), read = ui.box.querySelector('#compass-read');
  var me = ui.box.querySelector('#compass-me');
  read.setAttribute('aria-live', 'off');       // it changes all the time: a screen reader must not read each change

  var el = document.createElement('div');
  el.className = 'facing';
  el.innerHTML = '<svg viewBox="0 0 90 90" width="90" height="90" aria-hidden="true"><path d="M45 34 24 6Q45-5 66 6Z" fill="#1da1f2" fill-opacity="0.55" stroke="#fff" stroke-width="2"/></svg>';
  var arrow = new maplibregl.Marker({ element: el, rotationAlignment: 'map', pitchAlignment: 'map' }), shown = false;

  function in3d() { return !!(B.view3d && B.view3d.on()); }
  function standing() { return !!(B.stand && B.stand.on()); }           // js/stand.js: there the view turns with the phone
  function label() {
    var t = standing() ? (on ? 'Stop turning with my phone' : 'Turn with my phone') : in3d() && !on ? 'Compass: turn north up. Double tap to look straight down' :
      on ? 'Switch the compass off' : 'Compass: show which way I am facing';
    ui.box.hidden = !SENSOR && (!in3d() || standing());
    button.setAttribute('aria-pressed', String(on));
    button.setAttribute('aria-label', t);
    button.title = t;
    if (B.compass && B.compass.changed) B.compass.changed();
  }
  label();
  if (B.view3d) B.view3d.changed = label;
  // The red needle is north on the map; the blue mark on the rim is the way the visitor faces.
  function turn() {
    needle.setAttribute('transform', 'rotate(' + (-map.getBearing()).toFixed(1) + ' 16 16)');
    ask();
  }
  map.on('rotate', turn);

  geo.on('geolocate', function (e) { here = [e.coords.longitude, e.coords.latitude]; ask(); });
  function located() { return here && geo._watchState !== 'OFF'; }     // MapLibre is pinned

  // ---- Reading the sensor
  function screenAngle() {
    return (window.screen.orientation && window.screen.orientation.angle) || Number(window.orientation) || 0;
  }
  // The way the visitor faces, from the three angles, whether the phone lies flat, is held up or looks up at a summit: square to the
  // lower edge of the screen, laid on the ground. (The top edge and the back point opposite ways once the phone looks up, and cancel out at 45 degrees.)
  function fromAngles(e) {
    var A = e.alpha * RAD, b = (e.beta || 0) * RAD, g = (e.gamma || 0) * RAD, s = screenAngle() * RAD;
    var sa = Math.sin(A), ca = Math.cos(A), sb = Math.sin(b), cb = Math.cos(b), sg = Math.sin(g), cg = Math.cos(g);
    var top = [-cb * sa, cb * ca], right = [ca * cg - sa * sb * sg, sa * cg + ca * sb * sg];
    var x = right[0] * Math.cos(s) - top[0] * Math.sin(s), y = right[1] * Math.cos(s) - top[1] * Math.sin(s);
    if (Math.hypot(x, y) > 0.5) return Math.atan2(-y, x) / RAD;
    return Math.atan2(-ca * sg - sa * sb * cg, -sa * sg + ca * sb * cg) / RAD;       // that edge stands upright (the picture did not turn with the phone): the back of the phone
  }
  function reading(e) {
    var h;
    if (typeof e.webkitCompassHeading === 'number' && !isNaN(e.webkitCompassHeading)) {
      if (e.webkitCompassAccuracy < 0) { poor = true; return; }        // iPhone: no usable reading yet
      h = e.webkitCompassHeading + screenAngle();
      poor = e.webkitCompassAccuracy > 25;
    } else if ((e.absolute || e.type === 'deviceorientationabsolute') && e.alpha !== null) {
      h = fromAngles(e);
      poor = false;
    } else return;
    var at = located() ? here : map.getCenter().toArray();
    h += declination(at[1], at[0]);
    if (smooth === null) smooth = h;
    else smooth += (((h - smooth) % 360 + 540) % 360 - 180) * 0.2;     // the short way round, without the jitter
    got = true;
    ask();
  }
  function ask() { if (on && !frame) frame = window.requestAnimationFrame(draw); }
  function draw() {
    frame = 0;
    if (!on || !got) return;
    var h = (Math.round(smooth) % 360 + 360) % 360;
    me.setAttribute('transform', 'rotate(' + (smooth - map.getBearing()).toFixed(1) + ' 16 16)');
    me.setAttribute('visibility', 'visible');
    read.textContent = h + '° ' + NAMES[Math.round(h / 45) % 8] + (poor ? ' ?' : '');
    read.hidden = false;
    if (B.compass.turned) B.compass.turned();
    if (located()) {
      arrow.setLngLat(here).setRotation(smooth);
      if (!shown) { arrow.addTo(map); shown = true; }
    } else hideArrow();
    if (poor && !told) {
      told = true;
      B.toast('The compass is unsure. Move the phone in a figure 8, away from metal, magnets and the vehicle.', true);
    }
  }
  function hideArrow() { if (shown) { arrow.remove(); shown = false; } }

  // ---- On and off
  function start() {
    on = true; got = false; smooth = null; told = poor = false;
    label();
    window.addEventListener('deviceorientationabsolute', reading);
    window.addEventListener('deviceorientation', reading);
    clearTimeout(timer);
    timer = setTimeout(function () {
      if (!on || got) return;
      var calibrate = poor;
      stop();
      B.toast(calibrate ? 'The compass needs a moment. Move the phone in a figure 8, then tap the compass again.'
        : 'This device did not give a compass reading.', true);
    }, 5000);
    B.toast(standing() ? 'The view turns with your phone. If it is a little off, drag it sideways until the hills line up.' : located() ? 'Compass on, corrected to true north. The blue arrow shows which way you face.'
      : 'Compass on, corrected to true north. Tap “My location” to see the arrow on the map.');
  }
  function stop() {
    on = false;
    clearTimeout(timer);
    window.removeEventListener('deviceorientationabsolute', reading);
    window.removeEventListener('deviceorientation', reading);
    hideArrow();
    read.hidden = true;
    me.setAttribute('visibility', 'hidden');
    label();
  }
  var asking = false, last = 0;
  button.addEventListener('click', function () {
    var now = Date.now(), twice = now - last < 400;
    last = twice ? 0 : now;
    if (in3d() && !standing()) {
      if (on) stop(); else if (twice) B.view3d.birdsEye(); else B.view3d.northUp();       // switched on before 3D: the first tap switches it off, or nothing here could
      return;
    }
    if (twice) return;                         // the flat map already looks straight down
    toggle();
  });
  function toggle() {                          // only straight from a tap: iPhones insist
    if (on) { stop(); return; }
    if (asking) return;
    var D = window.DeviceOrientationEvent;
    if (typeof D.requestPermission !== 'function') { start(); return; }
    asking = true;                                                     // iPhone and iPad ask the visitor first
    D.requestPermission().then(function (answer) {
      asking = false;
      if (answer === 'granted') start();
      else B.toast('The compass is blocked. Close this page, open it again and choose Allow.', true);
    }, function () {
      asking = false;
      B.toast('The compass could not start. Tap it again.', true);
    });
  }
  B.compass = { sensor: SENSOR, on: function () { return on; }, heading: function () { return got ? smooth : null; }, toggle: toggle,
    changed: null, turned: null };
})();
