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
    var visibility = want ? 'visible' : 'none';
    IDS.forEach(function (id) {
      if (map.getLayer(id) && map.getLayoutProperty(id, 'visibility') !== visibility) map.setLayoutProperty(id, 'visibility', visibility);
    });
  }
  var check = document.getElementById('ride-check'), loading = false;
  var limits = document.getElementById('ride-limits'), more = document.getElementById('ride-more');
  function showLimits(say) {
    var closures = [], other = [];
    say.forEach(function (text) {
      var sentences = text.split(/(?<=\.)\s+/);
      var restriction = sentences.find(function (s) {
        return /closed|closure|no (?:off-road |overnight )?(?:riding|camping)|no motor vehicles|hours|sunset|sunrise/i.test(s);
      });
      if (restriction) closures.push(restriction);
      else other.push(text);
    });
    var visible = closures.length ? closures.slice(0, 3) : other.slice(0, 1);
    var top = visible.join('\n');
    var rest = say.filter(function (text) { return visible.indexOf(text) < 0; }).join('\n');
    var heading = closures.length > 3 ? closures.length + ' closures near here' : 'More local riding limits';
    if (limits.firstElementChild.textContent !== heading) limits.firstElementChild.textContent = heading;
    if (card.textContent !== top || more.textContent !== rest) {
      card.textContent = top;
      more.textContent = rest;
      limits.open = false;
    }
    card.hidden = !top;
    limits.hidden = !rest;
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
    check.hidden = !motor || !!places;
    if (!want) { if (places) draw(false); showLimits([]); return; }
    if (!places) {
      if (map.getZoom() < (motor ? 8 : 9)) { check.hidden = true; showLimits([]); return; }
      if (B.region && B.region().id !== 'US') return;
      // The list is small (14 KB) and asked for once, from the zoom where its words can show. If it is not there, a tap and a trip say so.
      if (loading) return;
      loading = true;
      check.textContent = 'Checking local riding limits…';
      B.permits.load().then(function () { loading = false; look(); tell(); }, function () {
        loading = false;
        check.textContent = 'Riding limits did not load. Ask the land manager.';
      });
      return;
    }
    look();
    draw(want);
    var nearby = motor ? inView() : [];
    var say = nearby.map(function (a) { return a.say; });
    if (motor && map.getZoom() >= 8) {
      var land = map.getLayer('land-fill') && map.queryRenderedFeatures({ layers: ['land-fill'] });
      var open = land && land.filter(function (f) { return /an open riding area$/.test(f.properties.name || ''); });
      if (open && open.length) {
        var names = Array.from(new Set(open.map(function (f) { return f.properties.name.replace(/, an open riding area$/, ''); })));
        say.unshift(names.join(' and ') + ': BLM allows riding off the mapped tracks in the open area. Follow posted limits and closures.');
      } else if (land && land.some(function (f) { return f.properties.name === 'Silver Lake State Park'; })) {
        say.unshift('Silver Lake: ride only in the designated ORV area, away from the water’s edge.' +
          (nearby.some(function (a) { return a.id === 'silver-lake'; }) ? '' : ' Closed to motor vehicles Nov 1 through Mar 31.'));
      }
    }
    showLimits(say);
  }
  B.alerts = { turn: function (want) { layer = want; tell(); }, tell: tell };
  map.on('moveend', tell);
  map.on('idle', function () { // Land can arrive after a vehicle was chosen.
    if (B.ride && B.ride() && places) tell();
  });
  VEHICLES.watchDay(function () { if (places && look()) tell(); });
  document.addEventListener('bcm:layers', tell);      // also when a vehicle is picked or the riding view closes
  B.alerts.turn(!!B.groups.filter(function (g) { return g.id === 'closures'; })[0].on);
})();
