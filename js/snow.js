/* Snow at a USDA mountain snow station (SNOTEL), measured every hour. Used by the main map and copied to the ski pages by tools/import_ski.py.
   Only the station's number is asked for, nothing about the visitor. A dated reading can be shown as historical. A missing or unreadable time cannot establish current snow. */
window.SnowReport = function (id, zone, place) {            // zone: the station's clock, hours from UTC
  'use strict';
  var HOUR = 3600000;
  function stamp(ms) { return new Date(ms + zone * HOUR).toISOString().slice(0, 16).replace('T', ' '); }
  function time(s) {
    if (typeof s !== 'string') return NaN;
    var m = /^(\d{4}-\d\d-\d\d)[ T]([01]\d|2[0-3]):([0-5]\d)(?::([0-5]\d)(\.\d{1,3})?)?(Z|[+-]\d\d:\d\d)?$/.exec(s.trim());
    if (!m) return NaN;
    var day = Date.parse(m[1] + 'T00:00:00Z');
    if (!Number.isFinite(day) || new Date(day).toISOString().slice(0, 10) !== m[1]) return NaN;
    var clock = m[1] + 'T' + m[2] + ':' + m[3] + ':' + (m[4] || '00') + (m[5] || '');
    return Date.parse(clock + (m[6] || 'Z')) - (m[6] ? 0 : zone * HOUR);
  }
  var now = Date.now(), url = 'https://wcc.sc.egov.usda.gov/awdbRestApi/services/v1/data?stationTriplets=' + encodeURIComponent(id) +
    '&elements=SNWD,TOBS&duration=HOURLY&beginDate=' + encodeURIComponent(stamp(now - 8 * 24 * HOUR)) + '&endDate=' + encodeURIComponent(stamp(now + HOUR));
  var stop = window.AbortController ? new AbortController() : null, timer = setTimeout(function () { if (stop) stop.abort(); }, 20000);
  return fetch(url, { credentials: 'omit', signal: stop ? stop.signal : undefined }).then(function (r) { if (!r.ok) throw new Error('snow station ' + r.status); return r.json(); }).then(function (d) {
    clearTimeout(timer);
    function values(code, low, high) {
      var e = ((d[0] || {}).data || []).filter(function (x) { return x.stationElement.elementCode === code; })[0];
      return (e ? e.values : []).filter(function (v) { return typeof v.value === 'number' && v.value >= low && v.value <= high; })
        .map(function (v) { return { t: time(v.date), v: v.value }; })
        .filter(function (v) { return Number.isFinite(v.t) && v.t <= now; }).sort(function (x, y) { return x.t - y.t; });
    }
    var snow = values('SNWD', 0, 400), air = values('TOBS', -60, 110), last = snow[snow.length - 1];
    if (!last) throw new Error('No current reading');
    function before(hours) {                         // the reading nearest that long ago, if there is one within 3 hours
      var want = last.t - hours * HOUR, best = null;
      snow.forEach(function (x) { if (Math.abs(x.t - want) <= 3 * HOUR && (!best || Math.abs(x.t - want) < Math.abs(best.t - want))) best = x; });
      return best ? Math.round(last.v - best.v) : null;
    }
    var a = air.filter(function (x) { return Math.abs(x.t - last.t) <= HOUR; }).pop();      // one line, one time: no older temperature beside it
    var out = { depth: Math.round(last.v), day: before(24), week: before(168), temp: a ? Math.round(a.v) : null, at: new Date(last.t), snow: snow, air: air };
    out.format = function () {
      var metric = window.BCM && window.BCM.units && window.BCM.units.metric;
      function amount(n) { return metric ? Math.round(n * 2.54) + ' cm' : n + (n === 1 ? ' inch' : ' inches'); }
      function change(n, when) { return n === null ? '' : n === 0 ? 'no change ' + when : (n > 0 ? 'up ' : 'down ') + amount(Math.abs(n)) + ' ' + when; }
      var parts = [change(out.day, 'since yesterday'), change(out.week, 'in a week')].filter(Boolean).join(', ');
      out.old = Date.now() - last.t > 3 * HOUR;
      if (Date.now() - last.t > 24 * HOUR) parts = '';
      out.main = (out.old ? 'Last reading: ' : '') + (metric ? amount(out.depth) : out.depth + ' in') + ' of snow' + (out.temp === null ? '' : ', ' + out.temp + '°F');
      var station = metric && place ? place.replace(/([\d,]+) ft\b/g, function (_, feet) {
        return window.BCM.units.height(Number(feet.replace(/,/g, '')) * 0.3048);
      }) : place;
      out.more = (parts ? parts.charAt(0).toUpperCase() + parts.slice(1) + '. ' : '') + 'USDA snow station' + (station ? ' at ' + station : '') + ', ' + out.at.toLocaleString('en-US', { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', minute: '2-digit', timeZoneName: 'short' });
    };
    out.format();
    return out;
  }).catch(function (e) { clearTimeout(timer); throw e; });
};
/* Where no such station stands near a ski area: NOAA's daily estimate for the middle of it (NOHRSC, 1 km squares). Natural snow only: resorts make and groom more.
   Asked for the resort's own middle, nothing about the visitor. No answer is said as nothing, never as "no snow". */
window.SnowEstimate = function (lng, lat) {
  'use strict';
  var d = 0.05, stop = window.AbortController ? new AbortController() : null;
  var url = 'https://mapservices.weather.noaa.gov/raster/rest/services/snow/NOHRSC_Snow_Analysis/MapServer/identify?f=json&geometryType=esriGeometryPoint&sr=4326&layers=all:3&tolerance=1' +
    '&returnGeometry=false&imageDisplay=400,400,96&geometry=' + lng.toFixed(4) + ',' + lat.toFixed(4) + '&mapExtent=' + [lng - d, lat - d, lng + d, lat + d].map(function (v) { return v.toFixed(3); }).join(',');
  function ask(tries) {                               // their server often fails once and then answers
    return fetch(url, { credentials: 'omit', signal: stop ? stop.signal : undefined }).then(function (r) { if (!r.ok) throw new Error('snow estimate ' + r.status); return r.json(); })
      .catch(function (e) { if (tries < 2 || stop && stop.signal.aborted) throw e; return new Promise(function (ok) { setTimeout(ok, 900); }).then(function () { return ask(tries - 1); }); });
  }
  var timer = setTimeout(function () { if (stop) stop.abort(); }, 20000);
  return ask(3).then(function (r) {
    clearTimeout(timer);
    var a = r.results && r.results[0] && r.results[0].attributes, m = a ? parseFloat(a['Service Pixel Value']) : NaN;
    if (!isFinite(m) || m < 0 || m > 25) throw new Error('no snow estimate');
    var out = {};
    out.format = function () {
      var metric = window.BCM && window.BCM.units && window.BCM.units.metric, n = Math.round(m * 39.37);
      out.main = n < 1 ? 'Little or no natural snow' : 'About ' + (metric ? Math.round(m * 100) + ' cm' : n + ' in') + ' of natural snow';
      out.more = 'From the latest map NOAA has published for the middle of the ski area. Runs with man-made snow can have more';
    };
    out.format();
    return out;
  }).catch(function (e) { clearTimeout(timer); throw e; });
};
// On a ski page: a line that fills itself in, <p data-snotel="978:ID:SNTL" data-zone="-8" hidden>.
document.addEventListener('DOMContentLoaded', function () {
  'use strict';
  Array.prototype.forEach.call(document.querySelectorAll('[data-snotel]'), function (p) {
    window.SnowReport(p.getAttribute('data-snotel'), +p.getAttribute('data-zone'), p.getAttribute('data-place')).then(function (r) {
      function write() {
        r.format();
        var b = document.createElement('strong'); b.textContent = (r.old ? '' : 'Now: ') + r.main;
        p.textContent = ''; p.appendChild(b); p.appendChild(document.createTextNode('. ' + r.more + '.')); p.hidden = false;
      }
      write();
      setInterval(write, 600000);                    // a page left open: "Now" does not stay for hours
    }, function () {
      p.textContent = 'USDA snow station: no current reading.';
      p.hidden = false;
    });
  });
});
