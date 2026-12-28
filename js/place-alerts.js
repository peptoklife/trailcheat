/* Trailcheat: riding places with hours (no riding at night) or closed ground whose outline nobody gives us: "alert" and "marks" in layers/permits.json.
   Hours are not a closure, so nothing is drawn in red and no outline is made up: words at the staging areas and, for a place with "along" (closed from sunset to sunrise), along the motor trails, with the
   closures layer or "What are you driving?" on, and a line on the card of the latter. The popup, files and trips say it through js/permits.js. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map || !B.permits) return;
  var map = B.map, card = document.getElementById('ride-place'), places = null, asOf = '', layer = false, IDS = ['alert-trails', 'alert-marks'], NIGHT = 'No motor vehicles from sunset to sunrise';
  function inView() {
    var b = map.getBounds();
    return places.filter(function (a) { return a.boxes.some(function (q) { return q[0] <= b.getEast() && q[2] >= b.getWest() && q[1] <= b.getNorth() && q[3] >= b.getSouth(); }); });
  }
  function draw(want) {
    var here = want && inView().length > 0;
    if (here && !map.getLayer('alert-marks') && B.font) {
      var squares = [].concat.apply([], places.filter(function (a) { return a.along; }).map(function (a) { return a.boxes; })).map(function (q) { return [[[q[0], q[1]], [q[2], q[1]], [q[2], q[3]], [q[0], q[3]], [q[0], q[1]]]]; });
      var paint = { 'text-color': '#5c3d00', 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.7 };
      B.src('mvum_trails');
      map.addSource('place_alerts', { type: 'geojson', data: points() });
      map.addLayer({ id: 'alert-trails', type: 'symbol', source: 'mvum_trails', minzoom: 12, filter: ['within', { type: 'MultiPolygon', coordinates: squares }],
        layout: { 'symbol-placement': 'line', 'symbol-spacing': 420, 'text-field': NIGHT, 'text-font': B.font, 'text-size': 11, 'text-offset': [0, -1] }, paint: paint });
      map.addLayer({ id: 'alert-marks', type: 'symbol', source: 'place_alerts', minzoom: 10,
        layout: { 'text-field': ['get', 'say'], 'text-font': B.font, 'text-size': 12, 'text-max-width': 14, 'text-anchor': 'top', 'text-offset': [0, 1.3], 'text-optional': false }, paint: paint });
    }
    IDS.forEach(function (id) { if (map.getLayer(id)) map.setLayoutProperty(id, 'visibility', want ? 'visible' : 'none'); });
  }
  function points() {
    return { type: 'FeatureCollection', features: [].concat.apply([], places.map(function (a) { return a.marks; })).map(function (m) {
      return { type: 'Feature', geometry: { type: 'Point', coordinates: [m[0], m[1]] }, properties: { say: m[2] } }; }) };
  }
  // A map left open over midnight: what holds on the new day at each place (js/permits.js goes by its own time zone) is looked up again.
  function look() {
    var now = B.permits.alerts(), is = JSON.stringify(now);
    if (is === asOf) return false;
    asOf = is; places = now;
    if (map.getSource('place_alerts')) map.getSource('place_alerts').setData(points());
    return true;
  }
  function tell() {
    var ride = B.ride && B.ride(), motor = !!ride && ride.kind !== 'bicycle', want = layer || motor;
    if (!want) { if (places) draw(false); card.hidden = true; return; }
    if (!places) {
      if (map.getZoom() < 9) { card.hidden = true; return; }
      if (B.region && B.region().id !== 'US') return;
      // The list is small (14 KB) and asked for once, from the zoom where its words can show. If it is not there, a tap and a trip say so.
      B.permits.load().then(function () { look(); tell(); }, function () {
        if (motor) { card.textContent = 'The list of riding hours and closed places did not load: ask the land manager.'; card.hidden = false; }
      });
      return;
    }
    look();
    draw(want);
    var say = motor ? inView().filter(function (a) { return !a.only || a.only.indexOf(ride.kind) >= 0; }).map(function (a) { return a.say; }) : [];
    card.textContent = say.join(' ');
    card.hidden = !say.length;
  }
  B.alerts = { turn: function (want) { layer = want; tell(); }, tell: tell };
  map.on('moveend', tell);
  VEHICLES.watchDay(function () { if (places && look()) tell(); });
  document.addEventListener('bcm:layers', tell);      // also when a vehicle is picked or the riding view closes
  B.alerts.turn(!!B.groups.filter(function (g) { return g.id === 'closures'; })[0].on);
})();
