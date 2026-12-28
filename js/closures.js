/* Trailcheat: closures in Idaho, from the list Idaho Parks and Recreation keeps (trails.idaho.gov): roads and trails closed by an
   order, and areas with a rule of their own.
   Drawn from our own dated copy (js/idaho-closures.json, made by tools/idaho_parks.py), loaded only when Idaho is on screen. Somebody
   who taps a spot in Idaho, or plans a trip there, also gets today's list, asked for once and used for half an hour: always the whole
   list, never the place, so the server cannot learn where a visitor is looking. It is checked against the server's own count.
   Words matter here. The list does not hold every closure, so nothing on it is never "open" or "no closures"; a list that did not come
   is said in the popup, with the date of our copy; an order whose end date has passed is still shown, and says so. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map) return;
  var map = B.map, L = window.LEGEND, $ = function (id) { return document.getElementById(id); };
  var SERVER = 'https://services1.arcgis.com/CNPdEkvnGl65jCX8/arcgis/rest/services/Idaho_Recreation_Trails/FeatureServer/';
  var KEEP = 30 * 60000, WAIT = 12000, AGAIN = 60000;
  // Field names as in tools/idaho_parks.py (FIELDS): change them together.
  var LISTS = { closures: [127, 'ID,NAME,OFFICE,PHONE,Date_Order_Signed,Date_Order_Expires,DateStart,DateEnd,Narrative,URL_1,EditDate'],
    areas: [123, 'Restricted_Area_Name,Restricted_Area_Type,OFFICE,OFFICE_PHONE,Date_Order_Signed,Date_Order_Expires,Date_Start,Date_End,Narrative,URL_1,EditDate'] };
  // copy: our dated file. live: today's list, with t, when it came. failed: when the last try failed.
  var copy = null, live = null, failed = 0, asking = null, getting = null, on = false;

  // ---- The two lists
  function ourCopy() {
    if (copy) return Promise.resolve(copy);
    if (!getting) getting = fetch('js/idaho-closures.json', { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) throw new Error('closures ' + r.status);
      return r.json();
    }).then(function (d) {
      if (!d.idaho || !d.closures.length || !d.areas.length) throw new Error('closures: not a list');
      copy = d; getting = null; draw(); return d;
    }).catch(function () { getting = null; return null; });
    return getting;
  }
  function ask(layer, query, signal) {
    return fetch(SERVER + layer + '/query?where=1%3D1' + query, { credentials: 'omit', cache: 'no-store', signal: signal }).then(function (r) {
      if (!r.ok) throw new Error('closures ' + r.status);
      return r.json();
    }).then(function (d) { if (!d || d.error) throw new Error('closures: the server sent an error'); return d; });
  }
  function list(name, signal) {
    var l = LISTS[name];
    return Promise.all([ask(l[0], '&f=geojson&outSR=4326&geometryPrecision=5&maxAllowableOffset=0.00005&outFields=' + l[1], signal), ask(l[0], '&f=json&returnCountOnly=true', signal)]).then(function (r) {
      var all = r[0].features, n = r[1].count;
      // The list has never been empty: an empty one is a fault at the source, and so is a line without its shape.
      if (!Array.isArray(all) || !n || all.length !== n || !all.every(function (f) { return f.geometry && f.geometry.coordinates; })) throw new Error('closures: not the whole list');
      return all;
    });
  }
  function fresh() { return !!live && Date.now() - live.t < KEEP; }
  function today() {                         // always comes back; look at fresh() after it
    if (fresh() || Date.now() - failed < AGAIN) return Promise.resolve();
    if (asking) return asking;
    if (navigator.onLine === false) { failed = Date.now(); return Promise.resolve(); }
    var stop = new AbortController(), timer = setTimeout(function () { stop.abort(); }, WAIT);
    asking = Promise.all([list('closures', stop.signal), list('areas', stop.signal)]).then(function (r) {
      live = { closures: r[0], areas: r[1], t: Date.now() }; failed = 0;
      draw();
    }).catch(function () { failed = Date.now(); }).then(function () { clearTimeout(timer); asking = null; say(); });
    return asking;
  }
  window.addEventListener('online', function () { failed = 0; });
  function best() { return live && (!copy || fresh() || new Date(live.t) > day0(copy.date)) ? live : copy; }
  function day0(iso) { var p = iso.split('-'); return new Date(+p[0], +p[1] - 1, +p[2]); }

  // ---- Words
  function day(d) { return d.toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }); }
  function time(t) {
    var d = new Date(t), c = d.toLocaleTimeString('en-US', { hour: 'numeric', minute: '2-digit' });
    return 'on ' + day(d) + ', ' + c;          // never "just now" or "today": the words stay on the screen while the time goes on
  }
  function lost(l) { return l ? 'The list could not be read again after that' : 'Today’s list could not be read'; }      // l: an earlier answer of this visit
  function changed(d) {
    var t = d.closures.concat(d.areas).reduce(function (n, f) { return Math.max(n, +f.properties.EditDate || 0); }, 0);
    return t ? ' Idaho Parks last changed it on ' + day(new Date(t)) + '.' : '';
  }
  function parse(s) {                        // '2026-12-31', or ''
    var m = /(\d{1,2})\/(\d{1,2})\/(\d{4}|\d\d)\b/.exec(s || ''), two = function (n) { return ('0' + n).slice(-2); };
    return m ? (+m[3] < 100 ? 2000 + +m[3] : m[3]) + '-' + two(m[1]) + '-' + two(m[2]) : '';
  }
  // The day it is there, never the day on the visitor's clock. Idaho has two time zones and the list does not say which: a closure starts
  // with the day in the eastern one (Mountain) and lasts to the end of its last day in the western one (Pacific). In doubt it is closed.
  var ZONES = ['America/Denver', 'America/Los_Angeles'];
  function today0(zone) {
    var p = {};
    new Intl.DateTimeFormat('en-US', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' }).formatToParts(new Date()).forEach(function (x) { p[x.type] = x.value; });
    return p.year + '-' + p.month + '-' + p.day;
  }
  // Is it in force on that day ('2027-06-01'; none: today)? No date, dates that do not fit, or an end that has passed while the list still has it: yes.
  function holds(from, last, day, zones) {
    var start = day && day > today0(zones[0]) ? day : today0(zones[0]);
    if (from && last && from >= last) return true;
    if (from && from > start) return false;
    return !(last && day && day > last && last >= today0(zones[1]));
  }
  function known(s) { return s && !/^(unknown|not stated|not determined|none|indefinite)$/i.test(String(s).trim()) ? String(s).trim() : ''; }
  function tidy(f) {
    var p = f.properties, area = !!p.Restricted_Area_Name;
    return { name: String((area ? p.Restricted_Area_Name : p.NAME) || 'Closure without a name').trim(), type: area ? p.Restricted_Area_Type || 'Area with a rule' : 'Closed road or trail',
      from: known(area ? p.Date_Start : p.DateStart), to: area ? p.Date_End : p.DateEnd, order: p.Date_Order_Expires, words: p.Narrative, office: p.OFFICE, phone: area ? p.OFFICE_PHONE : p.PHONE, url: p.URL_1 };
  }
  function when(c) {
    var a = parse(c.from), z = parse(c.to), o = parse(c.order), last = z > o ? z : o;
    var text = (c.from ? 'From ' + c.from + ', ' : '') + (known(c.to) ? 'until ' + known(c.to).replace(/^until /i, '') : 'no end date given');
    if (z && o && o !== z) text += '. The order itself runs out ' + day0(o).toLocaleDateString('en-US');
    if (a && last && a > last) return text + '. These dates do not fit each other: ask the office';
    if (last && last < today0(ZONES[1])) return text + '. That date has passed, but it is still on the list: it may have been renewed';
    if (a > today0(ZONES[0])) return text + '. Not started yet';
    return text;
  }
  function safe(url) {                       // only the agencies' own pages, never a social network or a file somewhere
    var u;
    try { u = new URL(url); } catch (e) { return ''; }
    return u.protocol === 'https:' && /(^|\.)(fs\.usda\.gov|blm\.gov|idaho\.gov)$/.test(u.hostname) ? u.href : '';
  }

  // Is this closure in force on that day (none: today)? A list that says it may be renewed has no end.
  function force(c, day) {
    var z = parse(c.to), o = parse(c.order), renew = /renew/i.test(c.to + ' ' + c.order);
    return holds(parse(c.from), renew ? '' : z > o ? z : o, day, ZONES);
  }
  // For js/ride.js: what this list closes to motors on that day, [{ polys } or { line }, ...]; null: no list. A rule on parking, or to stay on the routes, closes none.
  function closing(day) {
    var d = best(), out = [];
    if (!d) return null;
    d.closures.concat(d.areas).forEach(function (f) {
      var c = tidy(f), g = f.geometry;
      if (/off-route|parking/i.test(c.type + ' ' + c.name) || !force(c, day)) return;
      if (/Polygon/.test(g.type)) out.push({ polys: g.type === 'Polygon' ? [g.coordinates] : g.coordinates }); else lines(g).forEach(function (l) { out.push({ line: l }); });
    });
    return out;
  }

  // ---- What lies here
  function inside(polys, x, y) {
    return polys.some(function (rings) {
      var is = false;
      rings.forEach(function (r) {
        for (var i = 0, j = r.length - 1; i < r.length; j = i++) {
          if ((r[i][1] > y) !== (r[j][1] > y) && x < (r[j][0] - r[i][0]) * (y - r[i][1]) / (r[j][1] - r[i][1]) + r[i][0]) is = !is;
        }
      });
      return is;
    });
  }
  function lines(g) { return g.type === 'LineString' ? [g.coordinates] : g.type === 'MultiLineString' ? g.coordinates : []; }
  function metres(line, x, y) {              // from a point to a line
    var kx = Math.cos(y * Math.PI / 180) * 111320, ky = 110574, out = Infinity;
    for (var i = 1; i < line.length; i++) {
      var ax = (line[i - 1][0] - x) * kx, ay = (line[i - 1][1] - y) * ky, vx = (line[i][0] - line[i - 1][0]) * kx, vy = (line[i][1] - line[i - 1][1]) * ky;
      var u = Math.max(0, Math.min(1, -(ax * vx + ay * vy) / (vx * vx + vy * vy || 1)));
      out = Math.min(out, Math.hypot(ax + u * vx, ay + u * vy));
    }
    return out;
  }
  function find(d, test) {
    var seen = {}, out = [];
    d.closures.concat(d.areas).forEach(function (f) {
      var c = tidy(f), key = [c.name, c.type, c.from, c.to, c.order].join('|');      // the same name with other dates is another closure
      if (!seen[key] && test(f.geometry)) { seen[key] = true; out.push(c); }
    });
    return out;
  }
  function at(d, where, reach) {
    return find(d, function (g) {
      return /Polygon/.test(g.type) ? inside(g.type === 'Polygon' ? [g.coordinates] : g.coordinates, where.lng, where.lat)
        : lines(g).some(function (l) { return metres(l, where.lng, where.lat) <= reach; });
    });
  }
  function inIdaho(where) { return !!copy && inside([[copy.idaho]], where.lng, where.lat); }
  function near(where) { return where.lng > -117.3 && where.lng < -111 && where.lat > 41.95 && where.lat < 49.05; }

  // ---- Every popup in Idaho, with the layer on or off. The box is there at once and fills in.
  function row(to, k, v) {
    if (!v) return;
    var p = document.createElement('p'), b = document.createElement('strong');
    b.textContent = k + ': ';
    p.append(b, v);
    to.appendChild(p);
  }
  function fill(box, where, reach, waiting) {
    box.textContent = '';
    if (!copy && !live) {
      box.hidden = !near(where);
      row(box, 'Closures', waiting ? 'looking…' : 'the list did not load, so unknown here. Ask the land manager.');
      return;
    }
    if (copy && !inIdaho(where)) { box.hidden = true; return; }
    box.hidden = false;
    var d = best(), found = at(d, where, reach);
    box.className = found.length ? 'shut-box shut-here' : 'shut-box';
    if (found.length) {
      var h = document.createElement('h4');
      h.textContent = found.length > 1 ? found.length + ' closures or rules here' : /clos/i.test(found[0].type + found[0].name) ? 'Closure here' : 'Special rule here';
      box.appendChild(h);
    }
    found.forEach(function (c) {
      var one = document.createElement('div');
      row(one, c.name, c.type);
      row(one, 'When', when(c));
      row(one, 'Rule', c.words);
      row(one, 'Ask', c.office || (c.phone ? 'the office' : ''));
      var tel = /^\D*1?\D*(\d{3})\D*(\d{3})\D*(\d{4})\D*$/.exec(c.phone || '');
      if (tel) {
        var call = document.createElement('a');
        call.href = 'tel:+1' + tel[1] + tel[2] + tel[3]; call.textContent = 'Call ' + tel[1] + '-' + tel[2] + '-' + tel[3]; call.className = 'site-link shut-call';
        one.appendChild(call);
      } else row(one, 'Phone', c.phone);
      if (safe(c.url)) {
        var a = document.createElement('a');
        a.href = safe(c.url); a.textContent = 'The order or notice'; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'site-link';
        one.appendChild(a);
      }
      box.appendChild(one);
    });
    var src = d === live ? 'Idaho Parks’ list, read ' + time(live.t) + '.' : 'Our copy of Idaho Parks’ list, from ' + day(day0(copy.date)) + '.';
    var state = waiting ? ' Asking for today’s list…' : fresh() ? '' : ' ' + lost(live) + ', so newer closures may be missing.';
    if (found.length) row(box, 'Source', src + changed(d) + state);
    else if (fresh()) row(box, 'Closures', 'none listed at this spot. ' + src + ' It does not hold every closure: check with the land manager.');
    else if (waiting) row(box, 'Closures', 'asking for today’s list…');
    else row(box, 'Closures', 'not known since ' + (d === live ? time(live.t).replace(/^on /, '') : day(day0(copy.date))) + '. ' + lost(live) + '. Idaho Parks’ list had none at this spot then, but newer ones may exist: check with the land manager.');
  }
  function finger(where) {                   // as wide as a finger on the screen, at most 400 m, so that a tap on the drawn line always finds it
    var c = map.project(where), e = map.unproject([c.x + 12, c.y]);
    return Math.max(20, Math.min(400, Math.abs(e.lng - where.lng) * Math.cos(where.lat * Math.PI / 180) * 111320));
  }
  function box(where) {
    if (!near(where)) return null;
    var el = document.createElement('div'), reach = finger(where);
    el.className = 'shut-box';
    fill(el, where, reach, true);
    ourCopy().then(function () {
      if (copy && !inIdaho(where)) { fill(el, where, reach, false); return; }
      fill(el, where, reach, !fresh());
      return today().then(function () { fill(el, where, reach, false); });
    });
    return el;
  }

  function steps(line) {                     // points about every 25 m along a way
    var pts = [];
    line.forEach(function (p, i) {
      var q = line[i - 1], n = q ? Math.min(40000, Math.ceil(Math.hypot((p[0] - q[0]) * 80000, (p[1] - q[1]) * 111000) / 25)) : 1;
      for (var k = 1; k <= n; k++) pts.push(q ? [q[0] + (p[0] - q[0]) * k / n, q[1] + (p[1] - q[1]) * k / n] : p);
    });
    return pts;
  }
  // The order numbers written anywhere in these records, as bare digits: js/forest-orders.js leaves out what is here already.
  function numbers(some) {
    var out = {};
    (JSON.stringify(some).match(/\d[\d-]{4,}\d/g) || []).forEach(function (n) { out[n.replace(/-/g, '').replace(/^0+/, '')] = true; });
    return out;
  }

  // How a closure is named for a trip on that day: today counts too, and one that starts only after the day is said to.
  function named(name, now, then, from) {
    return name + (now && !then ? ', in force today, on the list to end before your day' : !now && then ? ', from ' + (from || 'a day before your trip') : !now ? ', only from ' + (from || 'a later day') : '');
  }

  // ---- A planned trip (js/plan.js): line, [[lng, lat], ...], and its day ('2027-06-01'). Promise of { names, later, orders, fresh, date }; names: closed
  // today or on that day. later: starts only after it.
  function along(line, trip) {
    if (!steps(line).some(function (p) { return near({ lng: p[0], lat: p[1] }); })) return Promise.resolve(null);
    var pts = steps(line);                       // touching or crossing a closed line counts too: better one warning too many
    return ourCopy().then(function () {
      if (copy && !pts.some(function (p) { return inIdaho({ lng: p[0], lat: p[1] }); })) return null;
      return today().then(function () {
        var d = best();
        if (!d) return { names: [], unknown: true };
        var hits = find(d, function (g) {
          var poly = /Polygon/.test(g.type), parts = poly ? (g.type === 'Polygon' ? [g.coordinates] : g.coordinates) : lines(g), w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
          (poly ? parts.map(function (r) { return r[0]; }) : parts).forEach(function (l) { l.forEach(function (p) { w = Math.min(w, p[0]); e = Math.max(e, p[0]); s = Math.min(s, p[1]); n = Math.max(n, p[1]); }); });
          return pts.some(function (p) {
            return p[0] > w - 0.001 && p[0] < e + 0.001 && p[1] > s - 0.001 && p[1] < n + 0.001 &&
              (poly ? inside(parts, p[0], p[1]) || parts.some(function (q) { return q.some(function (l) { return metres(l, p[0], p[1]) <= 20; }); }) : parts.some(function (l) { return metres(l, p[0], p[1]) <= 20; }));
          });
        }), names = [], after = [], told = [];
        hits.forEach(function (c) {
          var now = force(c), then = [].concat(trip || '').some(function (d) { return force(c, d); });
          var words = named(c.name + ' (' + c.type.toLowerCase() + ')', now, then, c.from), to = now || then ? names : after;
          if (now || then) told.push(c);
          if (to.indexOf(words) < 0) to.push(words);
        });
        return { names: names, later: after, orders: numbers(told), fresh: fresh(), date: d === live ? 'read ' + time(live.t) : 'our copy of ' + day(day0(copy.date)) };
      });
    });
  }

  // ---- Drawing. 'shut-anchor' (js/map.js) keeps the place in the drawing order.
  function draw() {
    say();
    if (B.orders) B.orders.draw();
    if (!on || !best() || !map.getLayer('shut-anchor')) return;
    var d = best(), sets = { closures: { type: 'FeatureCollection', features: d.closures }, closed_areas: { type: 'FeatureCollection', features: d.areas } };
    if (map.getSource('closures')) { map.getSource('closures').setData(sets.closures); map.getSource('closed_areas').setData(sets.closed_areas); return; }
    var credit = 'Idaho trails and closures: <a href="https://trails.idaho.gov/">Idaho Parks and Recreation</a>', mine = B.drawn.closures;
    var W = ['interpolate', ['linear'], ['zoom'], 7, 2, 12, 4.5, 16, 8], C = ['interpolate', ['linear'], ['zoom'], 7, 4, 12, 8, 16, 13];
    map.addSource('closures', { type: 'geojson', data: sets.closures, attribution: credit });
    map.addSource('closed_areas', { type: 'geojson', data: sets.closed_areas, attribution: credit });
    [{ id: 'shut-fill', type: 'fill', source: 'closed_areas', paint: { 'fill-color': L.shutArea.color, 'fill-opacity': 0.14 } },
      { id: 'shut-edge', type: 'line', source: 'closed_areas', layout: { 'line-join': 'round' }, paint: { 'line-color': L.shutArea.color, 'line-width': 2, 'line-dasharray': [3, 2] } },
      { id: 'shut-case', type: 'line', source: 'closures', layout: { 'line-join': 'round' }, paint: { 'line-color': '#ffffff', 'line-width': C } },
      { id: 'shut-line', type: 'line', source: 'closures', paint: { 'line-color': L.shutLine.color, 'line-width': W, 'line-dasharray': [1.4, 0.7] } },
      { id: 'shut-name', type: 'symbol', source: 'closures', minzoom: 11, layout: { 'symbol-placement': 'line-center', 'text-field': ['concat', 'Closed: ', ['coalesce', ['get', 'NAME'], '']], 'text-font': B.font, 'text-size': 11.5, 'text-offset': [0, 1.2] },
        paint: { 'text-color': L.shutLine.color, 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.7 } }].forEach(function (l) { map.addLayer(l, 'shut-anchor'); mine.splice(mine.length - 1, 0, l.id); });
    if (B.layers) B.layers.apply();
  }
  // Whose list it is and from when, once, as the heading of its samples.
  function heading(key) {
    var li = document.createElement('li'), span = document.createElement('span'), first = $('sec-closures').querySelector('.samples li[data-key="' + key + '"]');
    li.className = 'sample-head';
    span.setAttribute('role', 'status');
    li.appendChild(span);
    first.parentNode.insertBefore(li, first);
    return span;
  }
  var words = heading('shutLine'), gone = {};
  function missing(who, is) { gone[who] = is; $('failed-closures').hidden = !Object.keys(gone).some(function (k) { return gone[k]; }); }      // said also when the samples are folded
  function idahoShows() {
    var v = B.flatBounds();
    return v.getWest() < -111 && v.getEast() > -117.3 && v.getSouth() < 49.05 && v.getNorth() > 41.95;
  }
  function say() {
    var d = best();
    missing('idaho', on && idahoShows() && !d && !getting);
    words.textContent = 'Idaho Parks' + (!on || !idahoShows() ? '' : ': ') + (!on || !idahoShows() ? '' : !d ? (getting ? 'getting the list…' : 'the list did not load. None are drawn: that does not mean there are none.')
      : (d === live ? 'list read ' + time(live.t) : 'our copy of ' + day(day0(copy.date))) + (failed && !fresh() ? '. ' + lost(live) : ''));
  }
  function look() {
    if (!on || !idahoShows()) { say(); return; }
    if (copy) say(); else ourCopy().then(function () { draw(); });
  }
  function turn(want) { on = want; if (B.orders) B.orders.turn(want); if (on) { draw(); look(); } else say(); }
  map.on('moveend', look);
  B.closures = { turn: turn, box: box, along: along, closing: closing, covers: function (b) { return b[0] < -111 && b[2] > -117.3 && b[1] < 49.05 && b[3] > 41.95; }, copy: ourCopy, inView: idahoShows, dated: function () { return copy && copy.date; },
    // For js/forest-orders.js: the order numbers of the areas drawn, those at one spot once today's list has been asked for, and shared helpers.
    drawn: function () {                     // order number -> the areas drawn for it (lines do not count: the Forest Service's strip around one is wider)
      var d = best(), out = {};
      (d ? d.areas : []).forEach(function (f) {
        var g = f.geometry;
        Object.keys(numbers(f.properties)).forEach(function (n) { out[n] = (out[n] || []).concat(g.type === 'Polygon' ? [g.coordinates] : g.coordinates); });
      });
      return out;
    },
    here: function (where) {
      if (!near(where)) return Promise.resolve({});
      return ourCopy().then(function () { return copy && !inIdaho(where) ? null : today(); }).then(function () { return best() ? numbers(at(best(), where, finger(where))) : {}; });
    },
    kit: { missing: missing, lost: lost, heading: heading, inside: inside, metres: metres, steps: steps, finger: finger, row: row, safe: safe, day: day, time: time, day0: day0, today: today0, holds: holds, named: named } };
  var g = B.groups.filter(function (x) { return x.id === 'closures'; })[0];
  if (g.on && map.getLayer('shut-anchor')) turn(true);
})();
