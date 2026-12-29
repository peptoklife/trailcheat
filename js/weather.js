/* The forecast for any spot, from the National Weather Service, with its warnings and the snow depth there (NOAA's daily snow model).
   In Ontario: the forecast of Environment and Climate Change Canada for the nearest town it has one for, with the alerts that hold at the spot (canada()).
   Nothing is asked for until the visitor taps "Weather and snow". Then the spot, rounded to about 300 feet, goes to those two servers and to nobody else. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B) return;
  var map = B.map, $ = function (id) { return document.getElementById(id); };
  var bar = $('wx-bar'), out = $('wx-out'), sub = $('wx-sub'), list = $('wx-list'), detail = $('wx-detail'), warn = $('wx-warn'), snow = $('wx-snow'), link = $('wx-link');
  var job = 0, pin = null, on = false, last = null, checkedAt = 0, refresh = null, check = '', picked = null, checked = 0;
  var FRESH = 15 * 60000;
  var SNOW = 'https://mapservices.weather.noaa.gov/raster/rest/services/snow/NOHRSC_Snow_Analysis/MapServer/identify';

  var asked = [];                                    // requests under way: stopped when another spot is tapped or the bar closes
  function drop() { asked.forEach(function (a) { a.abort(); }); asked = []; }
  function get(url, tries, mine) {                   // their server often fails once and then answers
    mine = mine || job;
    if (mine !== job) return Promise.reject(new Error('another spot'));
    var stop = new AbortController(); asked.push(stop);
    var timer = setTimeout(function () { stop.abort(); }, 15000);
    return fetch(url, { credentials: 'omit', signal: stop.signal }).then(function (r) {
      if (!r.ok) { var e = new Error('weather ' + r.status); e.status = r.status; throw e; }
      return r.json();
    }).then(function (d) { clearTimeout(timer); return d; }, function (e) {
      clearTimeout(timer);
      if (tries > 1 && e.status !== 404) return new Promise(function (ok) { setTimeout(ok, 900); }).then(function () { return get(url, tries - 1, mine); });
      throw e;
    });
  }
  function el(tag, cls, text, to) { var n = document.createElement(tag); if (cls) n.className = cls; if (text) n.textContent = text; if (to) to.appendChild(n); return n; }
  // Always with the date and the zone: the visitor's clock can be in another one than the spot, and an old time must look old.
  function when(t, zone, minutes) {
    var d = new Date(t), o = { weekday: 'short', month: 'short', day: 'numeric', hour: 'numeric', timeZoneName: 'short' };
    if (!t || !isFinite(d)) return '';
    if (minutes) o.minute = '2-digit';
    if (zone) o.timeZone = zone;
    return d.toLocaleString('en-US', o);
  }
  function old(t) { var age = Date.now() - Date.parse(t); return !(age >= -3600000 && age <= 24 * 3600000); }      // no time given counts as old; a phone's clock may be slow, so up to an hour ahead is fine
  function rain(p) { var v = p.probabilityOfPrecipitation && p.probabilityOfPrecipitation.value; return v >= 5 ? v + '%' : ''; }

  function choose(p, b) {
    picked = p;
    Array.prototype.forEach.call(list.children, function (c) { c.setAttribute('aria-pressed', String(c === b)); });
    detail.textContent = p.name + ': ' + wind(p.detailedForecast || p.shortForecast);
  }
  var forecast, town, depthMetres, zone = '';
  function wind(speed) {
    return B.units.metric ? speed.replace(/([0-9]+)(?: to ([0-9]+))? mph/g, function (_, a, b) {
      return Math.round(a * 1.609344) + (b ? ' to ' + Math.round(b * 1.609344) : '') + ' km/h';
    }) : speed;
  }
  function days(periods) {
    var keep = Math.max(0, periods.slice(0, 14).findIndex(function (p) { return picked && p.name === picked.name && p.startTime === picked.startTime; }));      // the day picked stays picked
    list.textContent = '';
    periods.slice(0, 14).forEach(function (p, i) {
      var b = el('button', p.isDaytime ? 'wx-day' : 'wx-day wx-night', '', list);
      b.type = 'button';
      el('strong', '', p.name, b);
      el('span', 'wx-temp', p.temperature === '' ? '' : (p.label != null ? p.label : p.isDaytime ? 'High ' : 'Low ') + p.temperature + '°' + (p.temperatureUnit || 'F'), b);
      el('span', '', p.shortForecast, b);
      el('small', '', [rain(p) && 'Rain or snow ' + rain(p), p.windSpeed && 'Wind ' + wind(p.windSpeed)].filter(Boolean).join(' · '), b);
      b.addEventListener('click', function () { choose(p, b); });
      if (i === keep) choose(p, b);
    });
    list.scrollLeft = 0;
  }
  function depth(at, me) {
    var d = 0.05, q = '?f=json&geometryType=esriGeometryPoint&sr=4326&layers=all:3&tolerance=1&returnGeometry=false&imageDisplay=400,400,96&geometry=' + at.lng + ',' + at.lat +
      '&mapExtent=' + [at.lng - d, at.lat - d, at.lng + d, at.lat + d].map(function (v) { return v.toFixed(3); }).join(',');
    get(SNOW + q, 3).then(function (r) {
      if (me !== job) return;
      var a = r.results && r.results[0] && r.results[0].attributes, m = a ? parseFloat(a['Service Pixel Value']) : NaN;
      if (!isFinite(m) || m < 0 || m > 25) { snow.textContent = 'No snow depth reading came for this spot.'; snow.hidden = false; return; }      // never silence: it would look like "no snow"
      depthMetres = m;
      showDepth();
      snow.hidden = false;
    }, function () { if (me === job) { snow.textContent = 'Snow depth did not load.'; snow.hidden = false; } });
  }
  function showDepth() {
    var inches = depthMetres * 39.37;
    var amount = inches < 0.4 ? 'none, or a trace' : B.units.metric ? 'about ' + Math.round(depthMetres * 100) + ' cm' :
      inches < 1.5 ? 'about 1 in' : 'about ' + Math.round(inches) + ' in';
    snow.textContent = 'Snow on the ground: ' + amount + ' (the latest map NOAA has published, averaged over about ' + (B.units.metric ? '800 m' : 'half a mile') + ')';
  }
  function showForecast(P) {
    var up = P.elevation && P.elevation.value, made = when(P.updateTime, zone, true);
    sub.textContent = (typeof up === 'number' ? 'For about ' + (B.units.metric ? B.units.height(Math.round(up / 10) * 10) : (Math.round(up * 3.28084 / 50) * 50).toLocaleString('en-US') + ' ft') + '. ' : '') +
      'National Weather Service' + (made ? ', updated ' + made : '') + '.' + (!made ? ' No forecast update time was supplied. It may be old.' : old(P.updateTime) ? ' This forecast is more than a day old.' : '');
    days(P.periods);
  }
  document.addEventListener('bcm:units', function () {
    if (forecast) showForecast(forecast);
    if (town) showTown(town);
    if (typeof depthMetres === 'number') showDepth();
  });
  // Ontario: Environment and Climate Change Canada (api.weather.gc.ca, Data Server End-use Licence: credit it, and give its alerts unaltered).
  // Its forecasts are for towns: the nearest one is shown, with its distance. No snow depth there: said, never left out in silence.
  var CREDIT_CA = 'Contains information licenced under the Data Server End-use Licence of Environment and Climate Change Canada.';
  function en(v) { return v && v.en != null ? v.en : ''; }
  function showTown(t) {
    sub.textContent = 'The nearest town with a forecast, about ' + (B.units.metric ? t.far + ' km' : Math.round(t.far / 1.609) + ' mi') + ' away: it can differ here. Environment Canada' +
      (t.made ? ', issued ' + t.made : '') + '. Snow depth is not available for Ontario. ' + CREDIT_CA;
    days(t.periods);
  }
  function canada(at, me) {
    var lat = +at.lat.toFixed(3), lng = +at.lng.toFixed(3), API = 'https://api.weather.gc.ca/collections/', km = function (c) { return Math.hypot((c[0] - lng) * Math.cos(lat * Math.PI / 180), c[1] - lat) * 111.2; };
    link.textContent = 'Environment Canada'; link.href = 'https://weather.gc.ca/'; sub.textContent = CREDIT_CA;      // alerts can come without a forecast
    function towns(d, more) {
      return get(API + 'citypageweather-realtime/items?f=json&limit=60&bbox=' + [lng - d * 1.4, lat - d, lng + d * 1.4, lat + d].map(function (v) { return v.toFixed(2); }).join(','), 2, me).then(function (r) {
        if (!Array.isArray(r.features)) throw new Error('no list');
        // Some towns keep a forecast of weeks ago (Greater Sudbury in December 2026): the next town's is nearer the truth.
        var near = r.features.filter(function (f) { var g = f.properties.forecastGroup; return f.geometry && f.geometry.type === 'Point' && g && (g.forecasts || []).length && !old(en(g.timestamp)); });
        return near.length || !more ? near : towns(d * 4, false);
      });
    }
    towns(0.6, true).then(function (near) {
      if (me !== job) return;
      if (!near.length) { out.textContent = 'No Environment Canada forecast near this spot.'; return; }
      near.sort(function (a, b) { return km(a.geometry.coordinates) - km(b.geometry.coordinates); });
      var f = near[0], p = f.properties, g = p.forecastGroup, made = when(en(g.timestamp), '', true), far = Math.round(km(f.geometry.coordinates)), page = en(p.url);
      out.textContent = 'Forecast for ' + en(p.name);
      if (/^https:\/\/weather\.gc\.ca\//.test(page)) { link.href = page; link.textContent = 'Full forecast'; }
      var issued = en(g.timestamp);
      var periods = g.forecasts.map(function (x) {
        var t = ((x.temperatures || {}).temperature || [])[0] || {}, night = /night/i.test(en(x.period.textForecastName));
        var name = en(x.period.textForecastName);
        // These words refer to the bulletin's day, not the day the visitor opens it.
        if (/^(today|tonight|tomorrow)\b/i.test(name)) name += ' (as of ' + when(issued, '', true) + ')';
        return { name: name, isDaytime: !night, label: en(t['class']) === 'low' ? 'Low ' : en(t['class']) === 'high' ? 'High ' : '', temperature: en(t.value), temperatureUnit: 'C',
          shortForecast: en((x.abbreviatedForecast || {}).textSummary), detailedForecast: en(x.textSummary) };
      });
      town = { far: far, made: made, issued: issued, periods: periods };
      showTown(town);
    }).catch(function () {
      if (me !== job) return;
      out.textContent = 'The forecast did not load.';
      sub.textContent = (navigator.onLine === false ? 'It needs signal. ' : 'Their server may be busy. Try again. ') + CREDIT_CA;
      $('wx-again').hidden = false;
    });
    var d = 0.001;
    check = API + 'weather-alerts/items?f=json&limit=50&skipGeometry=true&bbox=' + [lng - d, lat - d, lng + d, lat + d].map(function (v) { return v.toFixed(3); }).join(',');
    get(check, 2, me).then(function (r) {
      if (me !== job) return;
      if (!Array.isArray(r.features)) throw new Error('no list');
      var on = r.features.map(function (f) { return f.properties; }).filter(function (p) { return p.status_en !== 'ended' && !(Date.parse(p.expiration_datetime) < Date.now()); });
      on.forEach(function (p) {
        var box = el('details', '', '', warn), name = p.alert_name_en || p.alert_short_name_en || 'weather alert';
        el('summary', '', name.charAt(0).toUpperCase() + name.slice(1) + (p.feature_name_en ? ': ' + p.feature_name_en : ''), box);
        el('p', '', p.alert_text_en || 'Read it at weather.gc.ca.', box);
      });
      warn.hidden = !on.length;
    }).catch(function () {
      if (me !== job) return;
      el('p', '', 'Weather alerts did not load: check them before you go.', warn); warn.hidden = false;
    });
  }
  function left(periods) { return (periods || []).filter(function (p) { return !(Date.parse(p.endTime) < Date.now()); }); }      // "Today" of an old forecast is over
  function load(at) {
    forecast = town = depthMetres = null; zone = check = '';
    checkedAt = checked = Date.now();
    clearTimeout(refresh);
    refresh = setTimeout(recheck, FRESH);
    drop();
    var region = B.regionAt(at), me = ++job, land = region && region.id, ends = [], spot = at.lat.toFixed(3) + ',' + at.lng.toFixed(3);
    last = at;
    link.hidden = false;
    out.textContent = 'Getting the forecast…'; sub.textContent = '';
    list.textContent = ''; detail.textContent = ''; warn.textContent = ''; warn.hidden = snow.hidden = true; $('wx-again').hidden = true;
    if (land === 'CH') {
      clearTimeout(refresh);               // no forecast of ours there: say so, and never let it look like "no warning"
      out.textContent = 'No forecast on this map for Switzerland yet.';
      sub.textContent = 'Weather, snow and warnings here come from US services only. Look at MeteoSwiss, and in winter at the avalanche bulletin (slf.ch), before you go.';
      link.textContent = 'MeteoSwiss';
      link.href = 'https://www.meteoswiss.admin.ch/';
      return;
    }
    if (land === 'ON') { canada(at, me); return; }
    if (!region) {
      clearTimeout(refresh);
      out.textContent = 'Weather coverage is unavailable here.';
      sub.textContent = 'Forecasts, warnings and snow depth have not been checked for this spot.';
      link.hidden = true;
      return;
    }
    // When a warning ends, by the clock at the spot; until that is known, by the visitor's
    function until() { ends.forEach(function (e) { var t = when(e.t, zone); e.to.textContent = e.name + (t ? ', until ' + t : ''); }); }
    var deep = false;
    function ground() { if (!deep) { deep = true; depth({ lat: at.lat.toFixed(3) * 1, lng: at.lng.toFixed(3) * 1 }, me); } }
    link.textContent = 'Full forecast';
    link.href = 'https://forecast.weather.gov/MapClick.php?lat=' + at.lat.toFixed(3) + '&lon=' + at.lng.toFixed(3);
    get('https://api.weather.gov/points/' + spot.split(',').map(Number).join(','), 3).then(function (p) {
      if (me !== job) return null;
      var url = p.properties && p.properties.forecast;
      zone = p.properties && p.properties.timeZone || '';
      until();
      if (!url || url.indexOf('https://api.weather.gov/') !== 0) { var e = new Error('no forecast'); e.status = 404; throw e; }
      ground();
      return get(url, 3);
    }).then(function (f) {
      if (me !== job) return;
      if (!f || !f.properties) throw new Error('no forecast');
      var P = f.properties;
      P.periods = left(P.periods);
      if (!P.periods.length) throw new Error('empty or old forecast');
      out.textContent = 'Weather here';
      forecast = P;
      showForecast(P);
    }).catch(function (e) {
      if (me !== job) return;
      out.textContent = e.status === 404 ? 'No National Weather Service forecast for this spot.' : 'The forecast did not load.';
      sub.textContent = e.status === 404 ? 'US coverage is unconfirmed here. Check local warnings and snow conditions.' : navigator.onLine === false ? 'It needs signal.' : 'Their server may be busy. Try again.';
      $('wx-again').hidden = e.status === 404;
      if (e.status !== 404) ground();              // another server: it can answer, or say that it did not
      else if (!deep) {
        snow.textContent = 'Snow coverage is unconfirmed here.';
        snow.hidden = false;
      }
    });
    check = 'https://api.weather.gov/alerts/active?point=' + spot;
    get(check, 2).then(function (a) {
      if (me !== job) return;
      if (!a || !Array.isArray(a.features)) throw new Error('no list');      // a broken answer is not "no warning"
      var good = a.features.filter(function (f) { return f && f.properties && f.properties.event; });
      var RANK = ['Extreme', 'Severe', 'Moderate', 'Minor'], rank = function (f) { var i = RANK.indexOf(f.properties.severity); return i < 0 ? 4 : i; };
      good.sort(function (x, y) { return rank(x) - rank(y); }).forEach(function (f) {
        var d = el('details', '', '', warn), P = f.properties;
        ends.push({ to: el('summary', '', '', d), name: P.event, t: P.ends || P.expires });
        el('p', '', [P.headline, P.instruction].filter(Boolean).join(' '), d);
      });
      until();
      if (good.length < a.features.length) el('p', '', 'Some weather warnings did not load: check them before you go.', warn);
      warn.hidden = !a.features.length;
    }).catch(function () {
      if (me !== job) return;
      el('p', '', 'Weather warnings did not load: check them before you go.', warn); warn.hidden = false;
    });
  }
  function recheck() {
    if (!on || !check || document.hidden) return;      // hidden: asked again when it is looked at
    clearTimeout(refresh);
    var wait = FRESH - (Date.now() - checkedAt);
    if (wait > 0) refresh = setTimeout(recheck, Math.min(wait, FRESH)); else renew();
  }
  // By itself, every 15 minutes. What stands there stays until their server answers: a lost signal must not take a forecast or a warning away.
  function renew() {
    var me = job, at = last, since = checked;
    checkedAt = Date.now();
    refresh = setTimeout(recheck, FRESH);
    get(check, 2, me).then(function () { if (me === job) load(at); }, function () {
      if (me !== job || !forecast && !town) return;
      var all = forecast && forecast.periods.length;
      if (forecast) forecast.periods = left(forecast.periods);
      if (forecast ? !forecast.periods.length : old(town.issued)) { load(at); return; }
      if (forecast && forecast.periods.length < all) showForecast(forecast);
      out.textContent = 'Last checked ' + when(since, zone, true) + '. It could not be renewed: the forecast and warnings may have changed.';
    });
  }
  document.addEventListener('visibilitychange', recheck);
  function open(at) {
    if (B.stand && B.stand.on()) { B.toast('Leave the standing view first.', true); return; }
    B.only('wx');
    on = true; bar.hidden = false; picked = null;
    if (!pin) pin = new window.maplibregl.Marker({ color: '#1f6f8b' });
    pin.setLngLat(at).addTo(map);
    load(at);
  }
  function close() {
    if (!on) return;
    on = false; job++; drop(); clearTimeout(refresh); bar.hidden = true;
    if (pin) pin.remove();
  }
  B.bars.wx = { hide: close };
  $('wx-close').addEventListener('click', function () { B.only(); });
  $('wx-again').addEventListener('click', function () { if (last) load(last); });
  $('tool-weather').addEventListener('click', function () { B.tools(false); open(B.spotAt() || map.getCenter()); });
  B.actions.unshift({ icon: 'weather', label: 'Weather & snow', run: function (c) { open(c.lngLat); } });
})();
