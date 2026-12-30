/* Trailcheat: plan a trip ahead, and follow it. A start, an end and points on the way become one route along real roads and
   trails. The way is found on this device (js/plan-worker.js) in road files that come from this site: no point, route or
   position is sent anywhere. Trips are kept in this browser only; a shared link holds them after the #, which no server sees.
   It never says that a road is open or legal: it says what the records say, and what they do not. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map || !document.getElementById('plan-bar')) return;
  var map = B.map, MI = 1609.344, MOST = 25, TRIPS = 30;
  function $(id) { return document.getElementById(id); }
  var bar = $('plan-bar'), out = $('plan-out'), sub = $('plan-sub'), list = $('plan-list'), notes = $('plan-notes'), title = $('plan-name');
  // Where a trip is: one country, each with its own machines and its own words. The American vehicle classes and records mean nothing abroad.
  var ONLY = { CH: ['car', 'bicycle', 'foot'] };
  var KINDS = { car: ['Jeep, truck or car', 'jeep'], atv: ['ATV, 50 in or less', 'atv'], utv: ['UTV, over 50 in', 'utv'], motorcycle: ['Dirt bike', 'moto'], bicycle: ['Bicycle', 'bike'], foot: ['On foot', 'hiker'] };
  // What goes with a trail on the list of the agency that runs it (OFFICIAL in tools/build_routes.py), always said. Read 27 Dec 2026: trailsheaven.com, trail rules
  // ("User permit required for all drivers and passengers", "Trails only open during daylight hours"), and West Virginia rule 204-1-3 (3.12: the hours; 3.24: the permit).
  var LISTS = { hatfield: 'on Hatfield-McCoy trails. Permit needed for every driver and passenger. Daylight only: nobody may be on the trails from half an hour after sunset to half an hour before sunrise. ' +
    'The lines are from the state’s list of 2021 and the trails are moved often: get the current map at trailsheaven.com. Closed signs and gates decide.' };
  var WORDS = 'Planned from OpenStreetMap records, not checked on the ground. Gates, snow, washouts, seasons and closures are not known. ' +
    'Signs and the Forest Service motor vehicle use map decide. Carry the offline map.';
  var WORDS_CH = 'Planned from OpenStreetMap records, with the trail classes of swisstopo, not checked on the ground. Weather, snow, detours and closures are not known, nor whether huts and lifts are open. ' +
    'The signs decide: look up closures and the avalanche bulletin before you go, and carry a map.';
  var WORDS_ON = 'Planned from OpenStreetMap records, with the Ontario Trail Network and the Ministry of Natural Resources’ roads, not checked on the ground. Gates, snow, washouts and closures are not known. ' +
    'Many trails ask for a pass or permit. The signs, the land manager and the municipality decide. Carry a map.';
  var WIDER = {};      // as in tools/build_routes.py
  var trips = [], cur = null, view = 'main', adding = false, legs = null, state = '', quiet = false, pins = [], gone = null, again = false;

  function el(tag, text, cls, parent) {
    var n = document.createElement(tag);
    if (text) n.textContent = text;
    if (cls) n.className = cls;
    if (parent) parent.appendChild(n);
    return n;
  }
  function button(text, icon, act, parent) {
    var b = el('button', text, '', parent);
    b.type = 'button';
    if (icon) b.dataset.icon = icon;
    b.addEventListener('click', act);
    return b;
  }
  function miles(m) { if (B.units.metric) return B.units.distance(m, 1); var v = m / MI; return v < 0.095 ? Math.max(10, Math.round(m * 3.28084 / 10) * 10) + ' ft' : v.toFixed(1) + ' mi'; }
  function hours(s) {
    var m = Math.max(5, Math.round(s / 300) * 5), h = Math.floor(m / 60);
    return (h ? h + ' h' : '') + (h && m % 60 ? ' ' : '') + (m % 60 ? m % 60 + ' min' : '');
  }
  function letter(i) { return String.fromCharCode(65 + i); }
  function tripPoints(t) {
    return t && t.pts && t.pts.length ? t.pts.map(function (p) { return [p.lng, p.lat]; }) : [map.getCenter().toArray()];
  }
  function today(t) { return B.daysAt(tripPoints(t || cur))[0]; }
  // The day a trip is for: a real one, and not gone by. A past day would find roads by a season that is over, and call today's closures none.
  function real(d) { var m = /^(\d{4})-(\d\d)-(\d\d)$/.exec(d || ''); return !!m && !isNaN(Date.parse(d)) && new Date(Date.UTC(+m[1], m[2] - 1, +m[3])).toISOString().slice(0, 10) === d; }
  function picked(t) { return t && real(t.day) && t.day >= today(t) ? t.day : ''; }
  function oldDay(t) { return !t || picked(t) || !t.day && !t.odd ? '' : (t.day ? 'This trip was planned for ' + said(t.day) + ', which has passed.' : 'The date of this trip is not a real day.') + ' It is checked for today: pick a new date.'; }
  // The day of today, picked by hand, is still two days where the trip lies in two time zones
  function routeDates() { var day = picked(cur); return B.daysAt(tripPoints(cur), day === today(cur) ? '' : day); }      // the day picked, or today: two days where its points lie in two time zones
  function routeDays() { return routeDates().map(VEHICLES.number); }
  function dayOf(t) { return picked(t) || today(t); }
  function clean(s, most) { return String(s == null ? '' : s).replace(/[\u0000-\u001f~]+/g, ' ').trim().slice(0, most); }
  function holeAt(i) { return cur && (cur.holes || []).filter(function (h) { return h.at === i; })[0]; }      // a point that could not be read stood before point i
  function gapped(all) { return all && all.map(function (l, i) { return holeAt(i + 1) ? { ok: false, why: 'hole' } : l; }); }
  function spot(p) { return p.lat.toFixed(4) + ', ' + p.lng.toFixed(4); }

  // ---- Kept on this device
  function landOf(q) { var r = q && B.regionAt(q); return r ? r.id : ''; }
  function land() { return cur && cur.pts.length ? landOf(cur.pts[0]) : B.region().id; }
  function fits(kind, where) { return !ONLY[where] || ONLY[where].indexOf(kind) >= 0; }
  function words() { return land() === 'CH' ? WORDS_CH : land() === 'ON' ? WORDS_ON : WORDS; }
  function called2(kind) { return land() === 'CH' && kind === 'car' ? 'Car' : KINDS[kind][0]; }
  function read(p) {                     // from storage or a link: only what is sound
    if (!p || !Array.isArray(p.pts)) return null;
    // A point that cannot be used leaves a hole: { at: the number of the point it stood before, n: how many }. The two beside it are not joined, or the trip would quietly be another one.
    var where = null, pts = [], holes = [];
    function hole(at, n) { var last = holes[holes.length - 1]; if (last && last.at === at) last.n += n; else holes.push({ at: at, n: n }); }
    p.pts.forEach(function (q, i) {
      (Array.isArray(p.holes) ? p.holes : []).forEach(function (h) { if (h && h.at === i && h.n > 0) hole(pts.length, Math.min(99, Math.round(h.n))); });
      var land = q && isFinite(q.lat) && isFinite(q.lng) && landOf(q);
      if (!land || where && land !== where || pts.length >= MOST) { hole(pts.length, 1); return; }
      where = land;
      pts.push({ lat: +(+q.lat).toFixed(5), lng: +(+q.lng).toFixed(5), name: clean(q.name, 60), straight: !!q.straight });
    });
    (Array.isArray(p.holes) ? p.holes : []).forEach(function (h) { if (h && h.at === p.pts.length && h.n > 0) hole(pts.length, Math.min(99, Math.round(h.n))); });
    return { id: clean(p.id, 20) || Date.now().toString(36), name: clean(p.name, 60), kind: !KINDS[p.kind] ? 'car' : fits(p.kind, landOf(pts[0])) ? p.kind : 'foot', day: real(p.day) ? p.day : '', odd: p.odd === true || !!p.day && !real(p.day) || undefined, pts: pts, holes: holes.length ? holes : undefined, choose: p.choose === true };      // choose: nobody has said yet how they travel
  }
  function keep() {
    if (!cur) return;
    if (!cur.loose) {
      var i = trips.map(function (t) { return t.id; }).indexOf(cur.id);
      if (cur.pts.length && i < 0) trips.unshift(cur);
      if (!cur.pts.length && i >= 0 && !cur.name) trips.splice(i, 1);
    }
    try { window.localStorage.setItem('trips', JSON.stringify({ now: cur.id, list: trips })); }
    catch (e) { B.toast('This browser could not save the trip. Save it to a file before you close the page.', true); }
  }
  try {
    var had = JSON.parse(window.localStorage.getItem('trips') || 'null');
    if (had && Array.isArray(had.list)) trips = had.list.map(read).filter(function (t) { return t && t.pts.length; }).slice(0, TRIPS);
    if (had) cur = trips.filter(function (t) { return t.id === had.now; })[0] || null;
  } catch (e) { trips = []; }
  function fresh() {
    var ride = B.ride && B.ride();
    if (B.region().id === 'CH') return { id: Date.now().toString(36), name: '', kind: B.mode || (cur && land() === 'CH' ? cur.kind : 'foot'), day: '', pts: [], choose: !B.mode };
    return { id: Date.now().toString(36), name: '', kind: B.mode || (ride && KINDS[ride.kind] ? ride.kind : cur ? cur.kind : 'car'), day: ride && real(ride.picked) && ride.picked >= B.daysAt([map.getCenter().toArray()])[0] ? ride.picked : '', pts: [], choose: !B.mode };
  }

  // ---- Finding the way
  var worker = null, warming = false, soon = null, asked = 0, areas = null, timer = null, checkedDays = '';
  function loadAreas() {
    if (!areas) {
      areas = B.completeDirectory().then(function (list) {
        if (list) return list;
        return fetch('layers/areas.json', { cache: 'no-cache' }).catch(function () { return fetch('layers/areas.json', { cache: 'force-cache' }); })
          .then(function (r) { if (!r.ok) throw new Error('areas'); return r.json(); });
      })
        .then(function (d) { return d.filter(function (a) { return a.files.indexOf('routes') >= 0; }).map(function (a) { return { id: a.id, from: a.from, name: a.name, box: WIDER[a.id] || a.box }; }); });
      areas.catch(function () { areas = null; });
    }
    return areas;
  }
  function finder(preload) {
    if (!preload) warming = false;
    if (!worker) {
      worker = new Worker('js/plan-worker.js');
      worker.onerror = function () {
        worker = null;
        if (warming) { warming = false; return; }
        failed('The route finder did not start. Check your signal and try again.');
      };
      worker.onmessage = answer;
    }
    return worker;
  }
  // An optional first-square read belongs only to the open planner.
  // Once a real request takes over, it owns the worker and its files.
  function stopWarm() {
    clearTimeout(soon);
    if (!warming) return;
    worker.terminate();
    worker = null;
    warming = false;
  }
  function mayWarm() {
    return !bar.hidden && !going && navigator.onLine !== false &&
      !(navigator.connection && navigator.connection.saveData) && !(B.savingMap && B.savingMap());
  }
  function warmFirst() {
    if (worker || !mayWarm()) return;
    var first = cur.pts[0];
    clearTimeout(soon);
    soon = setTimeout(function () { warm(first); }, 500);      // opened and closed again at once: nothing is asked for
  }
  function warm(first) {
    if (worker || !mayWarm()) return;
    loadAreas().then(function (as) {
      if (worker || !mayWarm() || !cur || cur.pts.length !== 1 || cur.pts[0] !== first) return;
      var area = as.find(function (a) {
        var b = a.box;
        return first.lng >= b[0] && first.lng < b[2] && first.lat >= b[1] && first.lat < b[3];
      });
      if (!area) return;
      var w = finder(true);
      warming = true;
      w.postMessage({ warm: area });
    }).catch(function () { stopWarm(); });
  }
  window.addEventListener('offline', stopWarm);
  if (navigator.connection && navigator.connection.addEventListener) navigator.connection.addEventListener('change', function () {
    if (navigator.connection.saveData) stopWarm();
  });
  document.addEventListener('bcm:saving-map', stopWarm);
  function failed(text) { state = 'failed'; legs = null; gone = text; show(); draw(); }
  // No way is looked for until the visitor has said how they travel: a route for a car would be a guess (and for a hiker, wrong).
  var detailsTrip;
  function find() {
    clearTimeout(timer);
    if (cur !== detailsTrip) {
      detailsTrip = cur;
      $('plan-details').setAttribute('aria-expanded', 'false');
      $('plan-details').textContent = 'Details';
    }
    legs = null; gone = null;
    var id = ++asked;
    if (cur && cur.pts.length === 1) warmFirst();
    if (!cur || cur.pts.length < 2 || cur.choose) { state = ''; show(); draw(); return; }
    state = 'busy';
    show(); draw();
    timer = setTimeout(function () {
      loadAreas().then(function (as) {
        if (id !== asked) return;
        var d = dayOf(cur).split('-'), days = routeDates();
        checkedDays = days.join();
        finder().postMessage({ id: id, areas: as, kind: cur.kind, days: days.map(VEHICLES.number), day: +d[1] * 100 + +d[2], dates: days, date: dayOf(cur), pts: cur.pts.map(function (p) { return [p.lng, p.lat]; }), straight: cur.pts.map(function (p) { return p.straight; }) });
      }).catch(function () { if (id === asked) failed('The road files did not load. Check your signal and try again.'); });
    }, 120);
  }
  function drop() { clearTimeout(timer); asked++; legs = null; gone = null; state = ''; again = false; }      // this trip is left: an answer still on its way is not for the next one
  function answer(m) {
    var r = m.data;
    if (r.line) { judged(r); return; }
    if (r.id !== asked || !cur) return;
    if (checkedDays !== routeDates().join()) { find(); return; }      // midnight came while it was worked out
    if (r.error === 'long') { failed('That is too far for one leg of a trip. Add points on the way, or split the trip.'); return; }
    noRoads = !r.error && !r.legs && !(r.missing && r.missing.length);
    r.legs = gapped(r.legs);
    if (noRoads && cur.pts.some(function (p, i) { return i && p.straight; })) {      // no road records here at all: the straight lines the visitor chose are the trip
      legs = gapped(cur.pts.slice(1).map(function (p) { return p.straight ? { straight: true } : { ok: false, why: 'none' }; }));
      shutBy = null; shutOld = false; shutSaved = ''; solved = dayOf(cur); state = 'done';
      gone = 'There are no road records for planning here yet.';
      B.planned = { ms: r.ms, areas: r.areas, legs: legs, closures: null };
      show(); draw();
      return;
    }
    if (r.error || !r.legs) { failed(r.missing && r.missing.length ? 'The road files did not load. Check your signal and try again.' : 'There are no road records for planning here yet. A straight line is all this map can draw.'); if (!r.error) legs = gapped(cur.pts.slice(1).map(function (p) { return p.straight ? { straight: true } : { ok: false, why: 'none' }; })); show(); draw(); return; }
    legs = r.legs;
    shutBy = r.closures; shutOld = !!r.stale; shutSaved = asOf(r.saved); solved = r.day;
    gone = r.missing.length ? 'The road files for ' + r.missing.join(' and ') + ' did not load: a way through there is missing.' : null;
    state = 'done';
    B.planned = { ms: r.ms, areas: r.areas, legs: legs, closures: shutBy };       // for the tests
    show(); draw();
    if (again && !bar.hidden) requestAnimationFrame(look);
  }

  // ---- Closures of layers/permits.json that the planner itself goes by ("shut", js/plan-worker.js). shutBy: { key: what is known }, or null: the list did not load
  var shutBy = null, shutOld = false, shutSaved = '', solved = '', noRoads = false, MONTHLY = ['January', 'February', 'March', 'April', 'May', 'June', 'July', 'August', 'September', 'October', 'November', 'December'];
  function said(d) {                    // "2027-05-31", "05-31", "04-sat1", "04-sun1", "09-mon1" or "09-tue1"
    var m = /^(?:(\d{4})-)?(\d\d)-(sat1|sun1|mon1|tue1|\d\d)$/.exec(d || '');
    return !m ? '' : m[3] === 'sat1' ? 'the first Saturday of ' + MONTHLY[m[2] - 1] : m[3] === 'sun1' ? 'the Sunday of the first weekend in ' + MONTHLY[m[2] - 1] : m[3] === 'mon1' ? 'the first Monday of ' + MONTHLY[m[2] - 1] : m[3] === 'tue1' ? 'the day after the first Monday of ' + MONTHLY[m[2] - 1] : MONTHLY[m[2] - 1] + ' ' + +m[3] + (m[1] ? ', ' + m[1] : '');
  }
  function asOf(day) {                  // the list came from the copy on the device: its rules count, and never as the newest. null: it did not
    return typeof day !== 'string' ? '' : (real(day) ? 'Closures as saved on ' + said(day) : 'Saved closures, the day is not known') + ', a newer list did not come.';
  }
  function why(c, linked) {                     // whose word, until when, and when we read it
    var a = c.days[0], b = c.days[1], until = c.usual ? ' By the agency\u2019s own words it is usually open by ' + said(c.usual) + ', and may open earlier.' : a && /^\d\d-/.test(a) ? ' Every year from ' + said(a) + ' to ' + said(b) + '.' : b ? ' Until ' + said(b) + '.' : ' No opening day is given.';
    return (linked ? '' : ' Source: ' + c.by + '.') + (c.how === 'shut' ? until : '') + ' We last read the official page on ' + said(c.read) + '. Check it before you go.';
  }
  function doubt(c, m, how) {
    var far = m ? ' (' + miles(m) + ' of this route)' : '';
    if (how === 'beside') return c.name + ': closed, and this line runs so close to it that it may be meant. Stay off it, or move the line.';
    return c.how === 'look' ? c.name + far + ': it was closed when we read the page. Check first whether it is open.' : c.how === 'usual' ? c.name + far + ': usually open by now, check first. It was closed when we last read the page' + '.' : c.how === 'after' ? c.late ? c.name + far + ': closed every year to ' + said(c.days[1]) + ', and longer if the ground is wet. Check first.' : c.name + far + ': its closure was to end on ' + said(c.days[1]) + ' and may have been made longer. Check first.'
      : c.name + far + ': may be closed that day. ' + c.unsure + (/\bask\b/i.test(c.unsure) ? '' : ' Ask ' + c.by + '.');
  }
  var toldShut = [];
  function shutNote(text, c) {          // one line, with the way to the page: the visitor can check
    var at = B.permits && B.permits.link && B.permits.link(c.link), all = text + why(c, at);
    if (toldShut.indexOf(all) >= 0) return;      // two parts of one closure with one name
    toldShut.push(all);
    var li = el('li', all, 'plan-warn', notes);
    if (!at) return;
    var a = el('a', 'Official page: ' + c.by, '', li);
    a.href = at; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'site-link';
  }
  // A way around a place that may be closed that day: which one, why, and whom to ask
  function skirting(c) {
    return 'Goes around ' + c.name + ', may be closed: ask ' + c.by + '. ' + (c.how === 'look' ? 'It was closed when we read the page.' : c.how === 'after' ? 'Its closure was to end on ' + said(c.days[1]) + ' and may last longer.' : c.unsure) + ' Another way may lead over it.';
  }
  // What the legs say of closures: { around: [keys], skirts: [keys], inside: [[letter, key]], maybe: { key: metres }, none: [keys] }
  function shuts() {
    var o = { around: [], skirts: [], rest: [], inside: [], maybe: {}, none: [], over: [], cross: [], beside: [] };
    function put(list, k) { if (shutBy[k] && list.indexOf(k) < 0) list.push(k); }
    if (shutBy) (legs || []).forEach(function (l, i) {
      var held = [];
      (l.inside || []).forEach(function (keys, n) { keys.forEach(function (k) { held.push(k); if (shutBy[k] && !o.inside.some(function (x) { return x[0] === letter(i + n) && x[1] === k; })) o.inside.push([letter(i + n), k]); }); });
      (l.around || []).forEach(function (k) { if (held.indexOf(k) < 0) put(l.ok ? o.around : o.none, k); });
      (l.skirts || []).forEach(function (k) { put(o.skirts, k); });
      Object.keys(l.over || {}).forEach(function (k) { if (!shutBy[k] || held.indexOf(k) >= 0) return; if (l.over[k] === 'shut') put(o.over, k); else if (l.over[k] === 'beside') put(o.beside, k); else o.maybe[k] = o.maybe[k] || 0; });
      Object.keys(l.cross || {}).forEach(function (k) { if (held.indexOf(k) < 0 && o.over.indexOf(k) < 0) put(o.cross, k); });
      Object.keys(l.maybe || {}).forEach(function (k) { if (shutBy[k]) o.maybe[k] = (o.maybe[k] || 0) + l.maybe[k]; });
    });
    o.rest = o.skirts.filter(function (k) { return o.maybe.hasOwnProperty(k); });      // over a piece of it, and around the rest
    o.skirts = o.skirts.filter(function (k) { return !o.maybe.hasOwnProperty(k) && o.around.indexOf(k) < 0; });
    o.everyone = o.cross.filter(function (k) { return shutBy[k].who === 'all'; });      // closed to everyone, on foot too: no line goes through it
    return o;
  }
  // The day the route was made for, also past midnight. Where the points lie in two time zones and it is closed on one of the two dates only (c.on), that date
  function thatDay(c) {
    var d = solved || dayOf(cur);
    return c.on ? 'on ' + c.on.map(said).join(' and ') + ' (your trip lies in two time zones)' : d === today() ? 'today' : 'on ' + said(d);
  }
  function shutNotes(o) {
    toldShut = [];
    if (!shutBy && noRoads) { note('Closed roads and trails are not known here. Check before you go.', true); return; }
    if (!shutBy) { note('The list of closures by parks and forests did not load. A road on this route may be closed: check before you go.', true); return; }
    if (shutSaved) note(shutSaved, true);
    if (shutOld) note('The newest list of closures by parks and forests could not be read. Closures may be missing here. Check with the park or forest before you go.', true);
    o.inside.forEach(function (x) { shutNote(x[0] + ' lies in a closure: ' + shutBy[x[1]].name + ', closed ' + thatDay(shutBy[x[1]]) + '. No route leads to that point. A straight line on the map is not a way in.', shutBy[x[1]]); });
    o.over.forEach(function (k) { shutNote('Your straight line runs along a road or trail that is closed ' + thatDay(shutBy[k]) + ': ' + shutBy[k].name + '.', shutBy[k]); });
    o.cross.forEach(function (k) { shutNote('Your straight line crosses ' + (shutBy[k].who === 'all' ? 'a place' : 'a road or trail') + ' that is closed ' + thatDay(shutBy[k]) + (shutBy[k].who === 'all' ? ' to everyone' : '') + ': ' + shutBy[k].name + '.', shutBy[k]); });
    o.none.forEach(function (k) { shutNote('No route, because this is closed ' + thatDay(shutBy[k]) + ': ' + shutBy[k].name + '.', shutBy[k]); });
    o.around.forEach(function (k) { shutNote('Left out, closed ' + thatDay(shutBy[k]) + ': ' + shutBy[k].name + '. This route goes around it.', shutBy[k]); });
    o.skirts.forEach(function (k) { shutNote(skirting(shutBy[k]), shutBy[k]); });
    o.beside.forEach(function (k) { if (o.over.indexOf(k) < 0) shutNote(doubt(shutBy[k], 0, 'beside'), shutBy[k]); });
    Object.keys(o.maybe).forEach(function (k) { shutNote(doubt(shutBy[k], o.maybe[k]) + (o.rest.indexOf(k) >= 0 ? ' This route goes around the rest of it.' : ''), shutBy[k]); });
  }

  // ---- The whole trip as one line, with where each point is along it
  function metres(a, b) { return B.math.metres(a, b); }
  function xy(p) { return [p.lng, p.lat]; }
  // The backcountry maps this trip touches in winter, by its own day
  function coldGround(t) { return cur ? B.winter((t ? t.roads.concat(t.lines) : []).concat(cur.pts.map(function (p) { return [xy(p)]; })), t && solved || dayOf(cur)) : []; }
  function ahead() { return !!cur && dayOf(cur) > today(cur); }          // the trip is for a day still to come: its forecast is not today's
  // While following: today, and the day the trip was planned for as long as it lies ahead
  function coldNow(t) {
    var found = B.winter([t.line]);
    (Array.isArray(t.days) ? t.days : []).forEach(function (d) { if (d >= today()) B.winter([t.line], d).forEach(function (b) { if (found.indexOf(b) < 0) found.push(b); }); });
    return found;
  }
  function whole() {
    if (!legs || legs.length !== cur.pts.length - 1) return null;
    var t = { road: 0, straight: 0, off: 0, secs: 0, open: 0, line: [], marks: [0], feats: [], roads: [], runs: [], lines: [], sums: {}, gates: 0, fords: 0, seasons: [], lists: [], offs: [], limits: [], widths: [], part: [] }, long = 0;
    function add(line, kind) {
      line.forEach(function (p) {
        var last = t.line[t.line.length - 1];
        if (last) long += metres(last, p);
        if (!last || last[0] !== p[0] || last[1] !== p[1]) t.line.push(p);
      });
      t.feats.push({ type: 'Feature', properties: { kind: kind }, geometry: { type: 'LineString', coordinates: line } });
    }
    legs.forEach(function (l, i) {
      var a = xy(cur.pts[i]), b = xy(cur.pts[i + 1]);
      if (l.straight) { add([a, b], 'straight'); t.straight += metres(a, b); t.lines.push([a, b]); }
      else if (l.ok) {
        var road = [];
        if (l.off[0] > 15) { add([a, l.ends[0]], 'straight'); t.off += l.off[0]; t.lines.push([a, l.ends[0]]); }
        l.parts.forEach(function (p) { add(p.line, p.bare ? 'bare' : 'road'); road = road.concat(road.length ? p.line.slice(1) : p.line); });
        if (l.off[1] > 15) { add([l.ends[1], b], 'straight'); t.off += l.off[1]; t.lines.push([l.ends[1], b]); }
        t.roads.push(road);
        t.runs = t.runs.concat(l.runs || [{ name: '', line: road }]);
        t.road += l.metres; t.secs += l.secs; t.gates += l.gates; t.fords += l.fords;
        Object.keys(l.sums).forEach(function (k) { t.sums[k] = (t.sums[k] || 0) + l.sums[k]; });
        l.seasons.forEach(function (s) { if (t.seasons.indexOf(s) < 0) t.seasons.push(s); });
        (l.offs || []).forEach(function (n) { if (t.offs.indexOf(n) < 0) t.offs.push(n); });
        (l.limits || []).forEach(function (n) { if (t.limits.indexOf(n) < 0) t.limits.push(n); });
        (l.widths || []).forEach(function (n) { if (t.widths.indexOf(n) < 0) t.widths.push(n); });
        (l.lists || []).forEach(function (n) { if (t.lists.indexOf(n) < 0) t.lists.push(n); });
        if (l.rubicon) t.rubicon = true;
        [0, 1].forEach(function (k) { if ((l.bare || [])[k]) { var n = letter(i + k); if (!t.part.some(function (x) { return x[0] === n; })) t.part.push([n, l.bare[k]]); } });
      } else t.open++;
      t.marks.push(long);
    });
    t.long = long;
    return t;
  }
  var NONE = { type: 'FeatureCollection', features: [] };
  function draw() {
    var alone = going && bar.hidden && !quiet, t = alone ? going : cur && whole(), pts = alone ? going.pts : cur ? cur.pts : [];      // out on the trip: that one, not the one in the card
    var data = t ? { type: 'FeatureCollection', features: t.feats } : NONE, shown = !bar.hidden || quiet || going;
    if (!shown) data = NONE;
    if (map.getSource('plan')) map.getSource('plan').setData(data);
    else if (data.features.length) try {
      var round = { 'line-cap': 'round', 'line-join': 'round' }, W = ['interpolate', ['linear'], ['zoom'], 9, 3.6, 14, 5.5, 18, 8], C = ['interpolate', ['linear'], ['zoom'], 9, 7.5, 14, 11, 18, 14];
      map.addSource('plan', { type: 'geojson', data: data });
      map.addLayer({ id: 'plan-case', type: 'line', source: 'plan', filter: ['!=', ['get', 'kind'], 'bare'], layout: round, paint: { 'line-color': '#ffffff', 'line-width': ['match', ['get', 'kind'], 'straight', 6, 9] } });
      map.setPaintProperty('plan-case', 'line-width', ['interpolate', ['linear'], ['zoom'], 9, ['match', ['get', 'kind'], 'straight', 5, 7.5], 14, ['match', ['get', 'kind'], 'straight', 6, 11], 18, ['match', ['get', 'kind'], 'straight', 7, 14]]);
      map.addLayer({ id: 'plan-road', type: 'line', source: 'plan', filter: ['==', ['get', 'kind'], 'road'], layout: round, paint: { 'line-color': '#123c33', 'line-width': W } });
      map.addLayer({ id: 'plan-bare-case', type: 'line', source: 'plan', filter: ['==', ['get', 'kind'], 'bare'], layout: round, paint: { 'line-color': '#123c33', 'line-width': C } });
      map.addLayer({ id: 'plan-bare', type: 'line', source: 'plan', filter: ['==', ['get', 'kind'], 'bare'], paint: { 'line-color': '#ffd24a', 'line-width': W, 'line-dasharray': [2, 1.2] } });
      map.addLayer({ id: 'plan-straight', type: 'line', source: 'plan', filter: ['==', ['get', 'kind'], 'straight'], paint: { 'line-color': '#d7263d', 'line-width': 3, 'line-dasharray': [2, 1.4] } });
    } catch (e) { map.once('style.load', draw); }
    pins.forEach(function (p) { p.remove(); });
    pins = !shown ? [] : pts.map(function (p, i) {
      var n = el('div', letter(i), 'plan-pin');
      n.setAttribute('aria-hidden', 'true');
      return new window.maplibregl.Marker({ element: n }).setLngLat([p.lng, p.lat]).addTo(map);
    });
  }
  function look() {                     // the whole trip, in the part of the map the card leaves free
    if (!cur || !cur.pts.length) return;
    again = state === 'busy';           // once more when the way is found: the card and the route take more room then
    var x0 = 180, y0 = 90, x1 = -180, y1 = -90, t = whole();
    (t ? t.line : []).concat(cur.pts.map(xy)).forEach(function (p) { x0 = Math.min(x0, p[0]); x1 = Math.max(x1, p[0]); y0 = Math.min(y0, p[1]); y1 = Math.max(y1, p[1]); });
    B.toRegion(cur.pts[0]);
    var room = map.getContainer(), frame = room.getBoundingClientRect(), card = bar.getBoundingClientRect();
    var low = bar.hidden ? 90 : frame.bottom - card.top + 16;
    var wide = room.clientWidth > 1100 && !bar.hidden, dock = !bar.hidden && room.clientWidth >= 700 && card.left > room.clientWidth * 0.4;
    var side = !bar.hidden && room.clientHeight <= 560 && card.left - frame.left > 120;
    var header = $('fresh');
    var top = header && !bar.hidden && getComputedStyle(header).visibility !== 'hidden' ? Math.max(46, header.getBoundingClientRect().bottom + 16) : 46;
    var bars = $('top-bars').getBoundingClientRect();
    if (bars.height) top = Math.max(top, bars.bottom - room.getBoundingClientRect().top + 16);
    var bottom = side ? 80 : dock ? 150 : wide ? 80 : low;
    top = Math.min(top, room.clientHeight - bottom - 40);
    var padding = { top: top, left: wide && !dock ? bar.offsetWidth + 50 : dock ? 50 : 40,
      right: side ? frame.right - card.left + 16 : dock ? bar.offsetWidth + 90 : wide ? 80 : 66, bottom: bottom };
    map.fitBounds([[x0, y0], [x1, y1]], { padding: padding, maxZoom: 15 });
  }

  // ---- The card
  function noRoadsAt(n, why) { return why === 'lost' ? 'The roads at ' + n + ' did not load.' : n + ' is off the map: there are no road records at that point.'; }
  function landWarning(distance) {
    return miles(distance) + ' may cross private land. Ask first.';
  }
  function leg(l, i) {                  // the row between two points
    var li = el('li', '', 'plan-leg', list), text = el('p', '', '', li), a = cur.pts[i], b = cur.pts[i + 1], direct = metres(xy(a), xy(b));
    if (!l) { text.textContent = state === 'busy' ? 'Finding the way…' : ''; return; }
    if (l.straight) {
      text.textContent = 'Straight line, ' + miles(direct) + '. Not a road or trail.';
      button('Find a road route', 'trip', function () { b.straight = false; changed(); }, li);
    } else if (l.ok) {
      text.textContent = miles(l.metres) + (l.via.length ? ' by ' + l.via.join(', ') : '');
      var bare = Math.min(l.metres, l.sums.norec + l.sums.near + l.sums.unlisted + l.sums.wide + l.sums.doubt + l.sums.unread + l.sums.called + l.sums.offseason), off = l.off.filter(function (o) { return o > 15; });
      if (l.bare) l.bare.forEach(function (w, k) { if (w) el('p', noRoadsAt(letter(i + k), w) + ' This leg is not complete.', 'plan-warn', li); });
      if (bare > 30) el('p', miles(bare) + ' with no clear record for your vehicle', 'plan-warn', li);
      if (l.sums.ground >= 30) el('p', landWarning(l.sums.ground), 'plan-warn', li);
      if (off.length) el('p', off.map(miles).join(' and ') + ' off the road, drawn as a straight line', '', li);
    } else {
      var who = l.end === 0 ? letter(i) : letter(i + 1);
      if (l.why === 'hole') { text.remove(); el('p', 'A point is missing here, so no way is drawn.', 'plan-warn', li); return; }
      el('p', l.why === 'far' ? 'No connected route. ' + who + ' is over a mile from any road or trail in the records that ' + (cur.kind === 'foot' ? 'you can walk.' : 'your vehicle could use.')
        : l.why === 'closure' ? 'No connected route that day: the way is closed. The notes below say what is closed.'
        : l.why === 'shut' ? 'No connected route for you. There are roads, but the records mark part of the way private, closed to your vehicle or closed on this date, or do not list it.'
        : l.why === 'none' ? 'No road records here.' : 'No connected route. No road or trail in the records joins these two points.', 'plan-warn', li);
      text.remove();
      button('Use a straight line, ' + miles(direct), 'straight', function () { b.straight = true; changed(); }, li);
    }
  }
  // ---- Closures on the way: js/closures.js (Idaho) and js/forest-orders.js, today's lists where they can be read. One answer for each way and day, asked for again
  // after half an hour. After PATIENCE without an answer it reads "not known", and "Follow" and "Save to file" wait no longer; a later answer still comes in.
  var checks = [], PATIENCE = 15000;
  function check(line, on) {                      // { is, forest }: what they said; both missing while the lists are being read
    if (!B.closures || line.length < 2) return { is: {}, forest: {} };
    var day = on || routeDates(), way = day + ' ' + line.join(' '), r = checks.filter(function (c) { return c.way === way; })[0];
    if (r && !(r.t && Date.now() - r.t > 30 * 60000)) return r;
    var old = r;
    checks = checks.filter(function (c) { return c !== r; }).slice(-3);
    checks.push(r = { way: way, line: line, day: day, is: old && old.is, forest: old && old.forest });      // while it is asked again, what is known stays
    var mine = r;
    function told() { show(); tellWhere(); }
    setTimeout(function () {
      if (mine.t) return;
      if (!mine.is) { mine.is = { unknown: true }; mine.forest = { unknown: true }; mine.slow = true; }
      else { mine.is = Object.assign({}, mine.is, { fresh: false }); mine.forest = Object.assign({}, mine.forest, { fresh: false }); }      // an older answer: said to be old
      mine.t = Date.now() - 25 * 60000;      // asked again in five minutes, should this never come back
      told();
    }, PATIENCE);
    B.closures.along(line, day).catch(function () { return { unknown: true }; }).then(function (a) {
      var forest = B.orders ? B.orders.along(line, a, day).catch(function () { return { unknown: true }; }) : null;
      return Promise.resolve(forest).then(function (o) { mine.t = Date.now(); mine.slow = false; mine.is = a || {}; mine.forest = o || {}; told(); });
    });
    return r;
  }
  function countyNames(line, on) { return B.county && line && line.length > 1 ? B.county.along(line, on || routeDates()) : []; }      // js/county-closures.js: no server to wait for
  function closuresShort(r) {                 // for the bar while following: [words, is it a warning]
    if (!r.is) return ['Checking lists of closures…', false];
    if (r.slow) return [(countyNames(r.line, r.day).length ? 'Closed, by a county: ' + countyNames(r.line, r.day).join('; ') + '. Other closures' : 'Closures on the way') + ': not known, the lists did not answer.', true];
    var both = [r.is, r.forest], names = countyNames(r.line, r.day), old = false, lost = false;
    both.forEach(function (x) { names = names.concat(x.names || []); if (x.unknown) lost = true; else if (x.names && !x.fresh) old = true; });
    var end = lost ? ' A list of closures did not load: others are not known.' : old ? ' Today’s list could not be read: newer ones are not known.' : '';
    return names.length ? ['Closed or with a rule of its own, on or touching the way: ' + names.join('; ') + '.' + end, true] : end ? ['Closures on the way: ' + end.trim(), true] : ['', false];
  }
  // Hikes and riding places with a permit, a pass, a timed entry or a closure on the way, and the state's rule for an off-highway vehicle (js/permits.js). Not there yet: said as soon as they are.
  var permitsAsked = '', permitsLost = 0;
  function runsOf(t) { return t.runs.concat(t.lines.map(function (l) { return { name: '', line: l }; })); }
  function ruleScope(t) {
    return window.PermitCells && window.PermitCells.lines(t.roads.concat(t.lines, cur.pts.map(function (p) { return [xy(p)]; })));
  }
  function permits(t) {
    if (!B.permits) return false;
    var scope = ruleScope(t), key = JSON.stringify([cur.id, cur.kind, cur.pts, dayOf(cur), t.roads.length, t.lines.length]);
    if (permitsLost && Date.now() - permitsLost > 60000) permitsAsked = '';      // tried again
    if (B.directoryPending() && /^(atv|utv|motorcycle)$/.test(cur.kind)) {
      note('State vehicle rules are not fully checked. Check the rules for each state before you go.', true);
    }
    if (B.permits.ready(scope)) { B.permits.trip(t.roads.concat(t.lines, cur.pts.map(function (p) { return [xy(p)]; })), cur.kind, dayOf(cur), runsOf(t)).forEach(function (s) { note(s, true); }); return false; }
    note(permitsAsked === key && permitsLost ? (cur.kind === 'foot' || cur.kind === 'bicycle' ? B.permits.lost.replace('This hike', 'This trip') : B.permits.lostRide.replace('This place', 'This trip')) : 'Not checked yet for permits, timed entry and closures.', true);
    if (permitsAsked === key) return !permitsLost;
    permitsAsked = key; permitsLost = 0;
    B.permits.load(scope).then(show, function () { if (permitsAsked === key) { permitsLost = Date.now(); show(); } });
    return true;                        // still being read: Follow and Save to file wait (15 seconds at most, js/permits.js)
  }
  function when() {                           // 'today', or 'today or on Jul 10, 2027': the days the closures were looked at for
    var d = dayOf(cur), p = d.split('-');
    return d === today() ? 'today' : 'today or on ' + new Date(+p[0], +p[1] - 1, +p[2]).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' });
  }
  function note(text, warn) { el('li', text, warn ? 'plan-warn' : '', notes); }
  // Keep the most important findings above the vehicle buttons on a phone.
  function routeWarning(t, checks) {
    var s = t.sums, messages = [], old = oldDay(cur);
    if (old) messages.push(old);
    if (cur.holes) messages.push('A point could not be read: the trip is not complete.');
    t.part.forEach(function (x) { messages.push(noRoadsAt(x[0], x[1]) + ' The trip is not complete.'); });
    // Idaho Parks' and the Forest Service's lists: their names say what each is. They hold what the way touches, and rules other than a closure: said, and Follow stays
    var listed = ((t.shut && t.shut.names) || []).concat((t.orders && t.orders.names) || []);
    if (listed.length) messages.push('Closure or rule on or touching the route: ' + listed.slice(0, 3).join('; ') + (listed.length > 3 ? ', and ' + (listed.length - 3) + ' more' : '') + '.');
    var passes = B.county && t.line.length > 1 ? B.county.along(t.line, routeDates()) : [];
    t.countyClosed = passes.length > 0;
    if (t.countyClosed) messages.push('County closure on or near route: ' + passes.join(', ') + '.');
    t.mistTrail = legs.some(function (leg) {
      return leg.ok && leg.via.indexOf('Mist Trail') >= 0 &&
        leg.parts.some(function (part) {
          return part.line.some(function (point) {
            return point[0] > -119.55 && point[0] < -119.52 && point[1] > 37.71 && point[1] < 37.74;
          });
        });
    });
    if (B.permits && B.permits.ready(ruleScope(t))) {
      var lines = t.roads.concat(t.lines, cur.pts.map(function (p) { return [xy(p)]; }));
      messages = messages.concat(B.permits.tripAlerts(lines, cur.kind, dayOf(cur), runsOf(t)));
    } else if (B.permits) {
      messages.push(permitsLost ? 'Permit and closure rules did not load. Check before you go.' : 'Checking permits and access rules…');
    }
    if (checks) {
      if (!checks.is) messages.push('Checking closure lists…');
      else if (checks.slow || [checks.is, checks.forest].some(function (x) { return x && x.unknown; })) messages.push('Closure checks incomplete. Ask before you go.');
      else if ([checks.is, checks.forest].some(function (x) { return x && x.names && !x.fresh; })) messages.push('Closure lists may be out of date.');
    }
    if (t.mistTrail) messages.push('Mist Trail sections close in winter. Check Yosemite conditions below.');
    var c = shuts(), names = function (keys) { return keys.map(function (k) { return shutBy[k].name; }).filter(function (n, i, all) { return all.indexOf(n) === i; }).join('; '); };
    if (!shutBy && land() === 'US') messages.push('Closures not checked.');
    if (c.inside.length) messages.push(c.inside.map(function (x) { return x[0]; }).filter(function (n, i, all) { return all.indexOf(n) === i; }).join(' and ') + ' in a closure: ' + names(c.inside.map(function (x) { return x[1]; })) + '.');
    if (t.ground && !c.everyone.length) messages.push('Straight line through closed ground. Move a point to go around it.');
    if (c.everyone.length) messages.push('Straight line through a closure: ' + names(c.everyone) + '. Move a point to go around it.');
    if (c.over.length) messages.push('Straight line along a closure: ' + names(c.over) + '.');
    if (c.none.length) messages.push('Closed: ' + names(c.none) + '.');
    if (c.around.length) messages.push('Goes around a closure: ' + names(c.around) + '.');
    if (c.skirts.length) messages.push('Goes around a possible closure: ' + names(c.skirts) + '. Ask first.');
    if (s.near > 0) messages.push('Possible closure: ' + miles(s.near) + ' beside or on a route listed as closed' +
      (land() === 'CH' ? '.' : ' to your vehicle.'));
    if (s.offseason > 0) messages.push(miles(s.offseason) + ' along a state trail closed to riders that day. Check the road it shares.');
    if (Object.keys(c.maybe).length || c.beside.length) messages.push('Possible closure: ' + names(Object.keys(c.maybe).concat(c.beside)) + '. Check first.');
    if (t.off > 0) messages.push(miles(t.off) + ' off route. Move the point to a connected road or trail to enable Follow.');
    if (s.ground >= 30 || s.tribal > 30 || s.military > 30) messages.push('Check land access.');
    if (s.unlisted > 0 || s.doubt > 0 || s.unread > 0 || s.called > 0 || s.norec > 30 || s.highway > 30) messages.push('Check vehicle access.');
    if (s.climb > 0) messages.push('Part of it is a climb, not a hiking trail.');
    if (s.permit > 0 || s.official > 0) messages.push('Permit required.');
    return Array.from(new Set(messages)).join(' ');
  }
  document.addEventListener('bcm:areas', function () {
    if (bar.hidden) return;
    if (B.directoryPending()) B.completeDirectory();
    else show();
  });
  document.addEventListener('bcm:units', function () { if (!bar.hidden) show(); tellWhere(); });
  function show() {
    if (bar.hidden || !cur) return;
    ['main', 'trips', 'marks', 'kind'].forEach(function (v) { $('plan-' + v).hidden = view !== v || adding; });
    $('plan-tap').hidden = !adding;
    var n = cur.pts.length, t = whole();
    if (adding) {
      $('plan-tap-out').textContent = !n ? 'Tap the map where the trip starts.' : 'Tap the map for the next point. ' + (n === 1 ? 'A is set.' : letter(0) + ' to ' + letter(n - 1) + ' are set.');
      $('plan-undo').disabled = !n;
      return;
    }
    if (view !== 'main') return;
    if (document.activeElement !== title) title.value = cur.name;
    title.hidden = !n;
    $('plan-title').hidden = !!n;
    var at = document.activeElement, row = at && at.closest && at.closest('#plan-list li'), held = row && [Array.prototype.indexOf.call(list.children, row), Array.prototype.indexOf.call(row.children, at)];
    list.textContent = ''; notes.textContent = '';
    function holeRow(i) {
      var h = holeAt(i);
      if (!h) return;
      var li = el('li', '', 'plan-leg plan-hole', list);
      el('p', h.n === 1 ? 'A point of this trip could not be read. Set it again, or take it out.' : h.n + ' points of this trip could not be read. Set them again, or take them out.', 'plan-warn', li);
      button(h.n === 1 ? 'Take it out' : 'Take them out', 'remove', function () { cur.holes = cur.holes.filter(function (x) { return x !== h; }); if (!cur.holes.length) delete cur.holes; if (cur.pts[i]) cur.pts[i].straight = false; changed(); $('plan-add-tap').focus(); }, li);
    }
    cur.pts.forEach(function (p, i) {
      holeRow(i);
      if (i) leg(legs && legs[i - 1], i - 1);
      var li = el('li', '', 'plan-point', list), mark = el('span', letter(i), 'plan-letter', li);
      mark.setAttribute('aria-hidden', 'true');
      var name = el('span', p.name || spot(p), 'plan-where', li), called = letter(i) + ', ' + name.textContent;
      [['up', 'Move ' + called + ' earlier', i > 0, function () { swap(i, i - 1); }], ['down', 'Move ' + called + ' later', i < n - 1, function () { swap(i, i + 1); }],
        ['remove', 'Remove ' + called, true, function () { cur.pts.splice(i, 1); closeUp(i); if (cur.pts[i]) cur.pts[i].straight = false; changed(); var next = list.querySelectorAll('[data-icon=remove]')[Math.min(i, n - 2)]; (next || $('plan-add-tap')).focus(); }]].forEach(function (d) {
        var b = button('', d[0], d[3], li);
        b.setAttribute('aria-label', d[1]);
        b.disabled = !d[2];
      });
    });
    holeRow(n);
    if (held) {                         // the rows are new: the keyboard stays where it was
      var same = list.children[held[0]] && list.children[held[0]].children[held[1]];
      if (same) same.focus({ preventScroll: true });
    }
    $('plan-help').hidden = n > 1;
    $('plan-help').textContent = n ? 'Now add the next place.' : 'Pick a start, then each place on the way. You can also tap any spot on the map and choose “Add to trip”.';
    var checking = false, ok = t && state === 'done', any = ok && (t.road > 0 || t.straight > 0);
    var details = $('plan-details');
    details.hidden = !any;
    var overview = !!any && details.getAttribute('aria-expanded') !== 'true';
    var changedView = bar.classList.contains('plan-overview') !== overview;
    bar.classList.toggle('plan-overview', overview);
    if (changedView && any && !again && !bar.hidden) requestAnimationFrame(look);
    out.hidden = n < 2 || !!cur.choose; sub.hidden = true; sub.textContent = '';
    if (n > 1) {
      out.textContent = state === 'busy' ? 'Finding the way…' : state === 'failed' ? gone : !t ? '' :
        (any ? miles(t.road + t.straight + t.off) + (legs.length > 1 ? ' in ' + legs.length + ' legs' : '') : 'No connected route') + (any && t.open ? ', ' + (t.open === 1 ? 'one leg' : t.open + ' legs') + ' without a route' : '') + (any && (t.part.length || cur.holes) ? '. Not complete' : '');
      if (any && cur.kind === 'car' && t.road > 0) {
        sub.hidden = false;
        sub.textContent = 'Roughly ' + hours(t.secs) + ' to ' + hours(t.secs * 1.5) + ' of driving, from the posted speed limit where this map has it and typical speeds for each kind of road elsewhere. Snow, rough ground and stops take longer.';
      }
    }
    var ours = land() !== 'CH' && land() !== 'ON' && B.closures && ok && t.line.length > 1, r = ours ? check(t.line) : null, waiting = false;
    if (r) { t.shut = r.is; t.orders = r.forest; checking = !t.shut; }
    if (ok) {
      t.ground = !!B.permits && B.permits.ready(ruleScope(t)) && t.lines.length > 0 && B.permits.closedGround(t.lines, picked(cur));
      var warning = routeWarning(t, r);
      if (warning) {
        sub.hidden = false;
        sub.textContent = warning;
        sub.classList.add('plan-warn');
      } else sub.classList.remove('plan-warn');
      if (t.mistTrail) {
        var park = el('li', '', 'plan-warn', notes);
        var conditions = el('a', 'Yosemite trail closures and winter route', '', park);
        conditions.href = 'https://www.nps.gov/yose/planyourvisit/conditions.htm';
        conditions.target = '_blank';
        conditions.rel = 'noopener';
      }
      if (gone) note(gone, true);
      if (land() === 'US') { var shutting = shuts(); t.inShut = shutting.inside.length > 0 || shutting.over.length > 0 || shutting.everyone.length > 0; shutNotes(shutting); }
      waiting = permits(t);
      var s = t.sums, mine = cur.kind === 'foot' ? 'you' : 'your vehicle';
      if (s.norec > 30) note(miles(s.norec) + ': access for ' + mine + ' is unknown.', true);
      if (s.cross > 30) note(miles(s.cross) + ' of a route on BLM\u2019s list cross or touch state, private or other land, which the list does not cover: obey the signs, and ask before you go.', true);
      if (s.unlisted > 30 && land() === 'ON') note(miles(s.unlisted) + ' on roads the ministry lists with limits, without saying which. Read the signs.', true);
      else if (s.unlisted > 30) note(miles(s.unlisted) + ' on ground where motor vehicles may use only the routes on BLM’s list, and this part is not on it. Ask BLM before you drive it.', true);
      if (s.doubt > 0) note(miles(s.doubt) + ' where the land’s own agency lists your vehicle, but by Idaho Parks’ record it may be closed to it, or closed part of the year. Ask the land manager before you go.', true);
      if (s.called > 0) note(miles(s.called) + ' on a road or trail whose own name says closed on that day, though its record lists it. Ask the ranger district before you go.', true);
      if (s.unread > 0) note(miles(s.unread) + ' with a limit on record that this map cannot check for ' + mine + ': \u201c' + t.limits.slice(0, 3).join('\u201d; \u201c') + '\u201d' + (t.limits.length > 3 ? ' and ' + (t.limits.length - 3) + ' more' : '') + '. Ask the land manager before you go.', true);
      var court = t.limits.map(VEHICLES.court).filter(Boolean)[0];
      if (court && notes.textContent.indexOf(court.link) < 0) {      // the notice for this ground (js/permits.js) says it with the same page
        var more = el('li', court.why + ' ', 'plan-warn', notes), page = el('a', 'BLM\u2019s page on this closure', 'site-link', more);
        page.href = court.link; page.target = '_blank'; page.rel = 'noopener noreferrer';
      }
      if (land() === 'CH' && s.near > 0) note(miles(s.near) + ': beside or partly on a way recorded as closed. Check it before you go.', true);
      else if (s.near > 30) note(miles(s.near) + ': beside or partly on a route listed as closed to your vehicle. Check it before you go.', true);
      if (s.highway > 30) note(miles(s.highway) + ' on main roads. ' + (land() === 'ON' ? 'Rules differ by municipality (Ontario Regulation 316/03): ask it.' : 'Check local OHV rules.'), true);
      if (s.ground >= 30) note(landWarning(s.ground), true);
      if (land() === 'CH') {
        if (s.tribal > 0) note(miles(s.tribal) + ' have a limit on traffic on record, by hours, weight, width or kind of vehicle: read the signs.', true);
        if (s.listed > 0) note(miles(s.listed) + ' are only for people who live there or visit someone or something on that road (“Zubringerdienst”). Do not use them to drive through.', true);
      } else if (s.tribal > 30) note(miles(s.tribal) + (land() === 'ON' ? ' cross First Nation land: ask the First Nation first.' : ' cross tribal land: ask the tribe first.'), true);
      if (s.military > 30) note(miles(s.military) + ' cross military or other restricted federal land. It can be closed to you, also without notice.', true);
      if (s.alpine > 0) note(miles(s.alpine) + ' of alpine hiking trail (white-blue-white marks) or as hard: snow, glaciers, scree and climbing are possible. Only for experienced mountaineers with the right gear.', true);
      if (s.mountain > 30) note(miles(s.mountain) + ' of mountain hiking trail (white-red-white marks) or as hard: steep, narrow and exposed in places. For sure-footed hikers with good boots.', true);
      if (s.unsigned > 30) note(miles(s.unsigned) + ' of path without signs or a difficulty on record.', true);
      if (s.reserve > 30) note(miles(s.reserve) + ' cross a federal wildlife reserve or the National Park: stay on the marked ways and read the signs about dogs and seasons.', true);
      if (s.season > 0) note('Part of it has limits by season or hour' + (t.seasons.length ? ': ' + t.seasons.join('; ') : '') + '.', true);
      if (s.offseason > 0) note(miles(s.offseason) + ' run along a state trail that is closed to riders that day' + (t.offs.length ? ': ' + t.offs.join('; ') : '') + '. The road it shares may be closed too: check the signs and the state\u2019s page.', true);
      t.lists.forEach(function (n) { if (Object.prototype.hasOwnProperty.call(LISTS, n)) note(miles(s.official) + ' ' + LISTS[n], true); });
      if (s.permit > 0) note('Part of it needs a permit.', true);
      if (t.rubicon) note('Rubicon Trail: ' + B.RUBICON, true);
      if (s.fourwd > 0) note(miles(s.fourwd) + ' are recorded as four-wheel drive only.', true);
      if (s.rough > 0) note(miles(s.rough) + ' are recorded as very rough.', true);
      if (s.climb > 0) note(miles(s.climb) + ' of climbing or scrambling route, by its name or its grade in OpenStreetMap: steep rock, snow and falls are possible. Not a hiking trail. Only for people with the skill and the gear.', true);
      if (s.narrow > 0) note(miles(s.narrow) + ' of trail for vehicles 62 inches wide or less only. The trail signs do not show the width.', true);
      if (s.wide > 0) note(miles(s.wide) + ' follow a route that the Forest Service lists only for 4x4s over 50 inches wide. A width limit may keep yours out: check the printed map.', true);
      if (s.clear > 0) note(miles(s.clear) + ' are listed for high-clearance vehicles that day, not for low passenger cars.', true);
      if (s.width > 0) note(miles(s.width) + ' of trail where a wide machine may not fit: the width is limited or not recorded.', true);
      if (t.widths.length) note('BLM width limits on or near this trip: ' + t.widths.map(function (n) { return typeof n === 'number' ? 'under ' + n + ' inches' : n; }).join(', ') + '. Check the signs for your trail.', true);
      if (t.gates) note(t.gates + (t.gates === 1 ? ' mapped gate or barrier.' : ' mapped gates or barriers.') + ' Others may exist.', true);
      if (t.fords) note(t.fords + (t.fords === 1 ? ' creek crossing without a bridge is' : ' creek crossings without a bridge are') + ' mapped.', true);
      if (land() === 'CH') note('Closed trails and roads in Switzerland are not on this map: read the signs, and ask before you go.', true);
      else if (land() === 'ON') note('Closures in Ontario are not on this map: ask the park, forest or club before you go, and read the signs.', true);
      else if (r) {       // js/closures.js (Idaho) and js/forest-orders.js: today's lists where they can be read
        var passes = countyNames(t.line);
        if (passes.length) note('On or touching the way, closed ' + when() + ' by what a county says: ' + passes.join('; ') + '. Tap it on the map for the dates and the county’s page.', true);
        if (checking) note('Checking lists of closures… “Follow” and “Save to file” wait for them, at most 15 seconds.');
        else if (r.slow) note('Closures: not known. The lists did not answer in time. Check for closures yourself before you go.', true);
        else if (t.shut.unknown) note('Idaho’s list of closures did not load. Check for closures yourself before you go.', true);
        else if (t.shut.names) {
          if (t.shut.names.length) note('On or touching the way, closed or with a rule of its own ' + when() + ', on Idaho Parks’ list: ' + t.shut.names.join('; ') + '. Tap it on the map for the rule and dates.', true);
          if (!t.shut.fresh) note('Closures in Idaho not checked: today’s list could not be read. ' + (t.shut.names.length ? 'What is named here is from ' : 'Nothing on this route is closed ' + when() + ' in ') + t.shut.date + ', but newer closures may exist.', true);
          else note((t.shut.names.length ? '' : 'Nothing on this route is closed ' + when() + ' on Idaho Parks’ list. ') + 'List ' + t.shut.date + '. It does not hold every closure.');
        }
        var after = ((t.shut && t.shut.later) || []).concat((t.orders && t.orders.later) || []);
        if (after.length) note('Starts after your day: ' + after.join('; ') + '.');
        if (!r.slow && t.orders && t.orders.unknown) note('The Forest Service’s closure orders did not load. Check for closures yourself before you go.', true);
        else if (t.orders && t.orders.names) {
          if (t.orders.names.length) note('On or touching the way, closed ' + when() + ' by Forest Service orders: ' + t.orders.names.join('; ') + '. Tap it on the map for the rule and dates.', true);
          var where = t.orders.date.charAt(0).toUpperCase() + t.orders.date.slice(1);
          if (!t.orders.fresh) note('Forest Service orders not checked: today’s list could not be read. ' + (t.orders.names.length || t.orders.also ? 'What is named here is from ' + t.orders.date : where + ', has none on this route for ' + when()) + ', but newer orders may exist.', true);
          else note((t.orders.names.length ? '' : t.orders.also ? 'The Forest Service lists the same order. ' : 'None of the Forest Service closure orders on its list closes this route ' + when() + '. ') + where + '. It does not hold every order, and other forests on the way are not known.');
        }
      }
      if (s.listed > 30 && land() === 'ON') note(miles(s.listed) + ' on trails recorded for your kind of vehicle. That does not say they are open: tap the trail for its pass and season.');
      else if (s.listed > 30 && land() !== 'CH') note(miles(s.listed) + ' listed for your vehicle. Orders and signs can differ.');
    }
    notes.hidden = !notes.childNodes.length;
    $('plan-key').hidden = !any;
    if (any) {
      var has = {};
      t.feats.forEach(function (f) { has[f.properties.kind] = true; });
      Array.prototype.forEach.call($('plan-key').children, function (li) { li.hidden = !has[li.dataset.kind]; });
    }
    $('plan-words').hidden = n < 2 || !!cur.choose;
    $('plan-words').textContent = words() + ' This is a plan to follow on the map, not turn-by-turn or voice navigation.';
    var hard = bar.querySelector('#plan-key [data-kind=bare]');
    hard.lastChild.textContent = land() === 'CH' ? 'Alpine trail, or no clear record: read the notes first' : 'No clear record for your vehicle: check first';
    B.winterBar($('plan-main'), null, coldGround(t), ahead());          // also for one point alone, and while no way is found: over the title, the first thing of the whole card
    var k = $('plan-vehicle');
    k.toggleAttribute('data-choose', !!cur.choose);
    ['plan-add-tap', 'plan-add-search', 'plan-add-me', 'plan-add-marks'].forEach(function (id) {
      $(id).disabled = !!cur.choose;
    });
    k.dataset.icon = KINDS[cur.kind][1];
    k.firstChild.textContent = called2(cur.kind);
    bar.dataset.land = land();                             // css/site.css leaves out the machines of another country
    var d = dayOf(cur).split('-');
    k.lastChild.textContent = d[1] ? new Date(+d[0], +d[1] - 1, +d[2]).toLocaleDateString('en-US', d[0] === today().slice(0, 4) ? { month: 'short', day: 'numeric' } : { month: 'short', day: 'numeric', year: 'numeric' }) : '';
    $('plan-add-marks').hidden = !B.marks().length;
    ['plan-follow', 'plan-climb', 'plan-gpx'].forEach(function (id) { $(id).disabled = !any; });
    $('plan-offline').disabled = !any || !B.saveTripOffline || land() !== 'US' || !!t.open || !!t.off || !!t.part.length || !!cur.holes || !!cur.loose;
    $('plan-follow').disabled = !any || !!t.open || !!t.off || !!t.part.length || !!cur.holes || !!t.countyClosed || !!t.inShut || !!t.ground || checking || waiting;
    $('plan-gpx').disabled = !any || checking || waiting;
    told = ok ? t : null;
    $('plan-see').disabled = !n;
    $('plan-send').disabled = !n || !!cur.choose;             // the link says how to travel
    $('plan-keep').hidden = !cur.loose;
    $('plan-trips-open').textContent = trips.length ? 'My trips (' + trips.length + ')' : '';
    $('plan-trips-open').hidden = !trips.length;
  }
  function closeUp(i) {                  // point i is gone: the holes behind it move up
    var all = cur.holes || [];
    cur.holes = [];
    all.forEach(function (h) { var at = h.at > i ? h.at - 1 : h.at, last = cur.holes[cur.holes.length - 1]; if (last && last.at === at) last.n += h.n; else cur.holes.push({ at: at, n: h.n }); });
    if (!cur.holes.length) delete cur.holes;
  }
  function swap(i, j) {
    var p = cur.pts[i];
    cur.pts[i] = cur.pts[j]; cur.pts[j] = p;
    cur.pts.forEach(function (q) { q.straight = false; });            // the legs are other legs now
    changed();
    var row = list.querySelectorAll('.plan-point')[j], b = row && (row.querySelector('[data-icon=' + (j < i ? 'up' : 'down') + ']:not(:disabled)') || row.querySelector('button:not(:disabled)'));
    if (b) b.focus();
  }
  function changed() {
    if (cur.pts[0]) cur.pts[0].straight = false;
    if (trips.length < TRIPS) delete cur.loose;      // a shared trip that was changed is the visitor's own now
    keep(); find();
  }
  function add(p, name) {
    if (!cur) cur = fresh();
    if (cur.pts.length >= MOST) { B.toast(MOST + ' points is the most for one trip.', true); return false; }
    if (!B.inArea(p)) { B.toast('That place is outside this map.', true); return false; }
    if (cur.pts.length && landOf(p) !== land()) { B.toast('A trip stays in one country. Plan a new trip for the other one.', true); return false; }
    if (!fits(cur.kind, landOf(p))) cur.kind = 'foot';      // the first point is in a country without records for that machine
    cur.pts.push({ lat: +p.lat.toFixed(5), lng: +p.lng.toFixed(5), name: clean(name, 60), straight: false });
    changed();
    return true;
  }
  var KIND_WORDS = $('plan-kind-words').textContent;
  function go(v) {
    if (adding && v !== 'main') tapping(false);
    view = v;
    if (v === 'trips') listTrips();
    if (v === 'marks') listMarks();
    if (v === 'kind') {
      bar.querySelector('[data-plan=car] span').textContent = land() === 'CH' ? 'Car' : 'Jeep or truck';
      $('plan-kind-words').textContent = land() === 'CH' ? 'Ways marked private or closed are left out, where the records say so. Cars keep to roads: forest roads are closed to motor vehicles by federal law, so tracks are left out too, unless a record says that cars may use them. Climbing routes are left out for everybody.' : land() === 'ON' ? 'Roads marked private, closed or not for your vehicle are left out, where the records say so. ATVs, side-by-sides and dirt bikes get a trail only where that use is on record. Some trails are closed to motors for part of the year: pick the day you go.' : KIND_WORDS;
      Array.prototype.forEach.call(bar.querySelectorAll('[data-plan]'), function (b) { b.setAttribute('aria-pressed', String(b.dataset.plan === cur.kind)); });
      $('plan-day').value = oldDay(cur) ? '' : dayOf(cur); $('plan-day').min = today();
    }
    show();
    bar.scrollTop = 0;
    if (v !== 'main') { var f = $('plan-' + v).querySelector('button'); if (f) f.focus(); }
  }
  function checkDay() {
    if (cur && legs && !bar.hidden && checkedDays !== routeDates().join()) find();
  }
  VEHICLES.watchDay(checkDay);
  function open() {
    if (B.stand && B.stand.on()) { B.toast('Leave the standing view first.', true); return false; }
    B.only('plan');
    // Opening the planner is a new request, even during the automatic retry pause.
    if (B.directoryPending()) B.completeDirectory(true);
    if (!cur) cur = fresh();
    if (B.mode && (!cur.pts.length || cur.choose)) {
      cur.choose = false;
      cur.kind = B.mode;
    }
    if (!cur.pts.length && !fits(cur.kind, land())) cur.kind = 'foot';
    B.closeSpot();
    bar.hidden = false; quiet = false; adding = false;
    go('main');
    if (cur.pts.length === 1) warmFirst();
    if (cur.pts.length > 1 && (!legs || checkedDays !== routeDates().join())) find(); else draw();
    return true;
  }
  function close() {
    stopWarm();
    tapping(false);
    bar.hidden = true; quiet = false;
    if (cur && cur.loose) { drop(); cur = null; }
    draw();
    B.only();
  }
  function tapping(on) {
    adding = on;
    B.busy = on;                        // map.js leaves taps alone while this is set
    bar.classList.toggle('plan-small', on);
    map.getCanvas().style.cursor = on ? 'crosshair' : '';
  }
  B.bars.plan = {
    hide: function () { if (bar.hidden) return; stopWarm(); quiet = true; if (adding) tapping(false); bar.hidden = true; },
    back: function () { if (quiet) { quiet = false; bar.hidden = false; show(); checkDay(); } }
  };

  // ---- Ways to add a point
  var NAMED = { sites: '', lakes: '', trails: 'On ', roads_added: 'On ' }, TOP = ['sites', 'trails', 'roads_added', 'lakes'];
  map.on('click', function (e) {
    if (!adding) return;
    function best(all) {
      return all.filter(function (f) { return f.source in NAMED && f.properties.name; })
        .sort(function (a, b) { return TOP.indexOf(a.source) - TOP.indexOf(b.source); })[0];
    }
    var near = best(B.ask([[e.point.x - 8, e.point.y - 8], [e.point.x + 8, e.point.y + 8]], map.getLayersOrder())) || best(B.layers.hiddenAt(e.lngLat, 11));      // what shows comes first
    if (add(e.lngLat, near ? NAMED[near.source] + near.properties.name : '')) show();
  });
  $('plan-add-tap').addEventListener('click', function () { tapping(true); show(); $('plan-tap-done').focus(); });
  $('plan-tap-done').addEventListener('click', function () { tapping(false); show(); look(); $('plan-add-tap').focus(); });
  $('plan-undo').addEventListener('click', function () { cur.pts.pop(); closeUp(cur.pts.length); changed(); });
  $('plan-add-search').addEventListener('click', function () {
    var box = $('find');
    bar.hidden = true; quiet = true;
    B.find(true);
    B.pick = function (p, name) { back(); if (add(p, name)) look(); };
    function back() { eye.disconnect(); B.pick = null; if (quiet) { quiet = false; bar.hidden = false; show(); checkDay(); setTimeout(function () { $('plan-add-search').focus({ preventScroll: true }); }, 60); } }      // later: Enter in the box must not press it
    var eye = new MutationObserver(function () { if (box.hidden) setTimeout(function () { if (B.pick) back(); }, 0); });
    eye.observe(box, { attributes: true, attributeFilter: ['hidden'] });
  });
  $('plan-add-me').addEventListener('click', function () { B.whereAmI(function (r) { if (!bar.hidden && add({ lng: r.at[0], lat: r.at[1] }, 'Where I was')) look(); }); });
  $('plan-add-marks').addEventListener('click', function () { go('marks'); });
  function listMarks() {
    var box = $('plan-marks-list');
    box.textContent = '';
    B.marks().forEach(function (m, i) { button(m.name || 'Marker ' + (i + 1) + ', ' + spot(m), 'pin', function () { go('main'); if (add(m, m.name || 'Marker ' + (i + 1))) look(); }, box); });
  }
  B.actions.push({ icon: 'trip', label: 'Add to trip', show: function (c) { return !c.closed && c.lead !== false; }, run: function (c) {
    var name = c.lead && c.lead.called || c.name || (c.source === 'sites' || c.source === 'lakes' ? c.props.name : '');
    if (!open()) return;
    if (add(c.lead || c.lngLat, name)) { if (cur.pts.length > 1) look();
      if (cur.choose) B.toast('Added to the trip. Now choose how you are traveling.'); else if (cur.pts.length < 2) B.toast('Added as the start of the trip. Now add the next place.'); }
  } });

  // ---- My trips
  function listTrips() {
    var box = $('plan-trips-list'), sure = null;
    box.textContent = '';
    trips.forEach(function (t) {
      var row = el('div', '', 'plan-trip', box);
      var b = button(t.name || (t.pts[0].name || 'Trip') + (t.pts.length > 1 ? ' to ' + (t.pts[t.pts.length - 1].name || spot(t.pts[t.pts.length - 1])) : ''), 'trip', function () { cur = t; legs = null; if (t.pts.length) B.unitsFor(t.pts[0]); keep(); go('main'); find(); look(); }, row);
      if (cur && t.id === cur.id) b.setAttribute('aria-current', 'true');
      el('small', t.pts.length + (t.pts.length === 1 ? ' point' : ' points') + ', ' + (t.choose ? 'way of traveling not chosen yet' : landOf(t.pts[0]) === 'CH' && t.kind === 'car' ? 'Car' : KINDS[t.kind][0].replace(/,.*/, '')), '', b);
      var x = button('', 'remove', function () {
        if (sure !== t) { sure = t; x.classList.add('plan-sure'); x.setAttribute('aria-label', 'Tap again to delete this trip'); B.toast('Tap the bin again to delete “' + b.firstChild.textContent + '”.'); return; }
        if (B.tripMap && B.tripMap(t.id) && window.confirm('Delete this trip’s offline map too? Choose Cancel to keep the map.')) {
          B.removeTripMap(t.id).then(function (done) {
            if (!done) B.toast('The offline map is still saved. Remove it in Saved maps after saving finishes.', true);
          }).catch(function () { B.toast('The offline map could not be deleted. Try again in Saved maps.', true); });
        }
        trips.splice(trips.indexOf(t), 1);
        if (cur && cur.id === t.id) { drop(); cur = fresh(); draw(); }
        keep();
        if (trips.length) go('trips'); else go('main');
      }, row);
      x.setAttribute('aria-label', 'Delete ' + b.firstChild.textContent);
    });
  }
  $('plan-trips-open').addEventListener('click', function () { go('trips'); });
  $('plan-new').addEventListener('click', function () {
    if (trips.length >= TRIPS) { B.toast(TRIPS + ' trips is the most this map keeps. Delete one first.', true); return; }
    cur = fresh(); legs = null; go('main'); find();
    (cur.choose ? $('trip-activities').firstElementChild : $('plan-add-tap')).focus();
  });
  $('plan-keep').addEventListener('click', function () {
    if (trips.length >= TRIPS) { B.toast(TRIPS + ' trips is the most this map keeps. Delete one first.', true); return; }
    delete cur.loose; keep(); show(); B.toast('Kept on this device, under My trips.');
  });
  title.addEventListener('input', function () { cur.name = clean(title.value, 60); keep(); });
  title.addEventListener('keydown', function (e) { if (e.key === 'Enter') title.blur(); });
  Array.prototype.forEach.call(bar.querySelectorAll('.plan-back'), function (b) { b.addEventListener('click', function () { go('main'); }); });

  // ---- Vehicle and day
  $('plan-vehicle').addEventListener('click', function () { go('kind'); });
  bar.addEventListener('click', function (e) {
    var b = e.target.closest('[data-plan]');
    if (!b) return;
    cur.kind = b.dataset.plan; cur.choose = false; B.mode = null;
    go('main'); changed(); $('plan-vehicle').focus();
  });
  $('plan-day').addEventListener('change', function () { cur.day = $('plan-day').value; delete cur.odd; changed(); });
  bar.addEventListener('keydown', function (e) {
    if (e.key !== 'Escape') return;
    e.stopPropagation();
    if (adding) $('plan-tap-done').click(); else if (view !== 'main') { go('main'); $('plan-vehicle').focus(); } else { close(); $('tools-open').focus(); }
  });
  $('plan-close').addEventListener('click', function () { close(); $('tools-open').focus(); });
  function expandDetails(open) {
    var details = $('plan-details');
    details.setAttribute('aria-expanded', String(open));
    details.textContent = open ? 'Show map' : 'Details';
    bar.classList.toggle('plan-overview', !open);
    bar.scrollTop = 0;
    if (!open) look();
  }
  $('plan-details').addEventListener('click', function () { expandDetails(this.getAttribute('aria-expanded') !== 'true'); });
  $('plan-see').addEventListener('click', function () {
    if (!$('plan-details').hidden) expandDetails(false);
    else look();
  });
  $('tool-plan').addEventListener('click', function () {
    B.tools(false);
    if (open()) { if (cur.pts.length) look(); (cur.choose ? $('trip-activities').firstElementChild : $(cur.pts.length ? 'plan-vehicle' : 'plan-add-tap')).focus({ preventScroll: true }); bar.scrollTop = 0; }
  });

  // ---- Climb, a file, a link
  var told = null;                      // the trip as it was last shown, with what is closed on it
  function called() { return cur.name || 'Trip'; }
  $('plan-climb').addEventListener('click', function () { var t = whole(); B.climb(t.roads.length ? t.roads : t.lines, called()); });
  $('plan-offline').addEventListener('click', function () {
    var t = whole();
    if (t && !this.disabled) B.saveTripOffline(cur.id, called(), t.line);
  });
  $('plan-gpx').addEventListener('click', function () {
    var t = whole(), d = solved || dayOf(cur), said = Array.prototype.map.call(notes.children, function (n) { var a = n.querySelector('a'); return n.textContent + (a ? ' ' + a.href : ''); }).join(' ');
    if (!sub.hidden && sub.classList.contains('plan-warn')) said = sub.textContent + ' ' + said;      // some warnings stand only under the title
    var about = 'Planned for: ' + called2(cur.kind) + (d ? ', ' + d : '') + '. ' + said + (said ? ' ' : '') + words() + ' This is not the legal authority. ' +
      'Roads © OpenStreetMap contributors, Open Database License (ODbL) 1.0, opendatacommons.org/licenses/odbl/1-0/, with ' + (land() === 'CH' ? 'trail classes © swisstopo' : land() === 'ON' ? 'Ontario Trail Network and Ministry of Natural Resources records (Open Government Licence – Ontario)' : 'Forest Service and BLM records') + ' where they match.';
    var tripDay = picked(cur) || (solved && solved !== today() ? solved : '');      // '': today, at each place by its own time zone
    function shut(lines) { return (told && told.part.length || cur.holes ? 'NOT COMPLETE: ' : '') + shutWord(lines); }
    function shutWord(lines) { return B.permits && B.permits.closedGround(lines, tripDay) ? 'CLOSED GROUND: ' : told && (told.countyClosed || told.inShut) ? 'CLOSED: ' : told && [told.shut, told.orders].some(function (x) { return x && x.names && x.names.length; }) ? 'CHECK CLOSURES: ' : ''; }
    var across = [B.winterText(B.winter(t.lines, d), ahead())].filter(Boolean).concat(!B.permits || !B.permits.ready(ruleScope(t)) ? ['Not checked for permits, timed entry and closures.'] : B.permits.tripAlerts(t.lines, cur.kind, d).concat(B.permits.grounds(t.lines, tripDay))).concat('A straight line between two points, not a road or trail. Not checked on the ground.', said, words()).join(' ');
    B.saveAs({ day: d, ahead: ahead(), file: cur.name || 'trip', name: called(), desc: about, osm: true, words: 'Your points and the route, with its warnings. ' + (t.open ? 'A leg without a route is not in it.' : ''),
      points: cur.pts.map(function (p, i) { return { at: xy(p), name: letter(i) + (p.name ? ' ' + p.name : '') }; }),
      tracks: (t.roads.length ? [{ name: shut(t.roads) + called(), desc: about, segs: t.roads }] : []).concat(t.lines.length ? [{ name: shut(t.lines) + 'Straight lines, not a road or trail', desc: across, segs: t.lines }] : []) });
  });
  function holes(i) { var h = holeAt(i), s = ''; for (var k = 0; h && k < h.n; k++) s += 'x,x,0,~'; return s; }      // the hole goes with the link
  function link() {                      // after the #: never reaches a server
    return window.location.origin + '/map#trip=1~' + cur.kind + '~' + encodeURIComponent(cur.name) + '~' + (picked(cur) ? cur.day + '~' : '') + cur.pts.map(function (p, i) {
      return holes(i) + p.lat.toFixed(5) + ',' + p.lng.toFixed(5) + ',' + (p.straight ? 1 : 0) + ',' + encodeURIComponent(p.name);
    }).join('~') + holes(cur.pts.length).replace(/^(.*)~$/, '~$1');
  }
  $('plan-send').addEventListener('click', function () {
    var cold = B.winterText(coldGround(whole()), ahead()), at = link(), full = (cold && cold + '\n') + called() + ', planned on Trailcheat. Not checked on the ground: ' + (/^(CH|ON)$/.test(land()) ? 'the signs decide' : 'signs and the motor vehicle use map decide') + '.\n' + at;
    function copy() {
      if (!navigator.clipboard) { window.prompt('Copy this:', cold ? full : at); return; }
      navigator.clipboard.writeText(full).then(function () { B.toast('Copied: a link that holds every point of this trip. Anyone with the link can see them.'); }, function () { window.prompt('Copy this:', cold ? full : at); });
    }
    if (navigator.share) navigator.share({ text: full }).catch(function (e) { if (!e || e.name !== 'AbortError') copy(); }); else copy();
  });
  function fromLink() {
    var m = /^#trip=1(?:~|%7E)(.+)$/i.exec(window.location.hash);
    if (!m) return;
    window.history.replaceState(null, '', window.location.pathname + window.location.search);
    try {
      var f = m[1].replace(/%7E/gi, '~').split('~').map(decodeURIComponent), dated = /^(\d{4}-\d\d-\d\d)?$/.test(f[2] || 'x') ? f.splice(2, 1)[0] : '';      // the day it is planned for: seasons and closures go by it. Links without one: today
      var t = read({ kind: f[0], name: f[1], day: dated, pts: f.slice(2).map(function (s) { var q = s.split(','); return { lat: parseFloat(q[0]), lng: parseFloat(q[1]), straight: q[2] === '1', name: q.slice(3).join(',') }; }) });
      if (!t || !t.pts.length) throw new Error('empty');
      t.loose = true;
      var lost = (t.holes || []).reduce(function (n, h) { return n + h.n; }, 0);
      if (B.stand && B.stand.on()) { B.toast('Leave the standing view first, then open the link again.', true); return; }      // the visitor's own trip stays
      drop();
      cur = t;
      B.unitsFor(t.pts[0]);
      if (open()) look();
      if (lost > 0) B.toast((lost === 1 ? 'One point' : lost + ' points') + ' of that trip could not be used: damaged, outside this map, or over ' + MOST + '. The trip is not complete.', true);
    } catch (e) { B.toast('That trip link is damaged, or its places are outside this map.', true); }
  }

  // ---- Following a trip: the visitor's own position against the route, on the device
  var goBar = $('trip-bar'), going = null, watch = null, lock = null, me = null, tick = null, along = 0, wasOff = null;
  function begin(t) {
    if (!navigator.geolocation) { B.toast('This device does not share its location with web pages.', true); return; }
    halt();
    judging = null; delete t.ruled; delete t.judged; delete t.closed; delete t.closedWarn;      // an answer about another trip is not for this one
    going = t; along = 0; me = null; wasOff = null;
    var c = [0];
    for (var i = 1; i < t.line.length; i++) c.push(c[i - 1] + metres(t.line[i - 1], t.line[i]));
    t.far = c;
    try { window.localStorage.setItem('trip-now', JSON.stringify({ kind: t.kind, name: t.name, names: t.names, line: t.line.map(function (p) { return [+p[0].toFixed(5), +p[1].toFixed(5)]; }), marks: t.marks.map(Math.round), feats: t.feats, pts: t.pts, days: t.days, notes: t.notes })); } catch (e) { /* no room: it works until the page closes */ }
    $('trip-go').hidden = true;
    goBar.hidden = false;
    watch = navigator.geolocation.watchPosition(function (g) {
      var first = !me;
      me = { at: [g.coords.longitude, g.coords.latitude], within: g.coords.accuracy, when: Date.now() };
      where(); tellWhere(); dot();
      if (first) map.easeTo({ center: me.at, zoom: Math.max(map.getZoom(), 13) });
    }, function (e) {
      if (e.code === 1) { stop(); B.toast('Location is blocked. Allow it for this site in your browser settings, then try again.', true); }
    }, { enableHighAccuracy: true, maximumAge: 1000, timeout: 60000 });
    tick = setInterval(tellWhere, 5000);
    if (B.geo && B.geo._watchState === 'OFF') B.geo.trigger();          // the map's own dot: the visitor's icon (js/me.js), and the map goes along with them
    awake(); tellNotes(); tellWhere(); draw(); dot();
  }
  function awake() {
    if (watch === null || !navigator.wakeLock || document.visibilityState !== 'visible') return;
    navigator.wakeLock.request('screen').then(function (l) { if (watch !== null) lock = l; else l.release(); }, function () { /* low battery */ });
  }
  document.addEventListener('visibilitychange', awake);
  function halt() {
    if (watch !== null) navigator.geolocation.clearWatch(watch);
    watch = null; me = null;
    if (lock) { lock.release(); lock = null; }
    clearInterval(tick);
  }
  function stop() {
    halt(); going = null; judging = null; $('trip-notes').hidden = true; goBar.hidden = true; $('trip-shut').hidden = true;
    try { window.localStorage.removeItem('trip-now'); } catch (e) { /* private mode */ }
    dot(); draw();
  }
  // Where on the route: the nearest piece, but a route can pass the same place twice, so among pieces about as near the one
  // next after where the visitor last was
  function where() {
    var L = going.line, k = Math.cos(me.at[1] * Math.PI / 180) * 111320, n = 111132, near = Infinity, all = [], i;
    for (i = 1; i < L.length; i++) {
      var ax = (L[i - 1][0] - me.at[0]) * k, ay = (L[i - 1][1] - me.at[1]) * n, vx = (L[i][0] - me.at[0]) * k - ax, vy = (L[i][1] - me.at[1]) * n - ay;
      var t = Math.max(0, Math.min(1, -(ax * vx + ay * vy) / (vx * vx + vy * vy || 1))), d = Math.hypot(ax + t * vx, ay + t * vy);
      all.push([d, going.far[i - 1] + t * (going.far[i] - going.far[i - 1]), i, t]);
      if (d < near) near = d;
    }
    var reach = near + Math.max(15, Math.min(60, me.within)), best = null, least = Infinity;
    all.forEach(function (a) {
      if (a[0] > reach) return;
      var step = a[1] - along, cost = (step < 0 ? -2 * step : step) + a[0];
      if (cost < least) { least = cost; best = a; }
    });
    along = best[1]; going.off = best[0];
    going.on = [L[best[2] - 1][0] + (L[best[2]][0] - L[best[2] - 1][0]) * best[3], L[best[2] - 1][1] + (L[best[2]][1] - L[best[2] - 1][1]) * best[3]];
  }
  var SIDES = ['north', 'northeast', 'east', 'southeast', 'south', 'southwest', 'west', 'northwest'];
  var warned = '', judging = null, judges = 0;
  // A trip that is followed was planned earlier, perhaps for another day: its line is held against today's closures, at the start, each new day and every half hour
  function lineDays(line) { return B.daysAt([line[0], line[line.length >> 1], line[line.length - 1]]); }
  function startOf(t) { return { lng: t.line[0][0], lat: t.line[0][1] }; }
  function abroad(t) { return /^(CH|ON)$/.test(landOf(startOf(t))); }
  function straights(t) { return t.feats.filter(function (f) { return f && f.properties && f.properties.kind === 'straight' && f.geometry && Array.isArray(f.geometry.coordinates); }).map(function (f) { return f.geometry.coordinates; }); }
  function judge() {
    var t = going, days = t && lineDays(t.line), key = days + ' ' + Math.floor(Date.now() / 18e5);
    if (!t || t.judged === key) return;
    t.judged = key;
    if (!t.closed && !abroad(t)) t.closed = 'Closures and seasons: not checked yet.';
    if (!KINDS[t.kind]) { judging = null; t.closed = 'Closures and seasons: not checked again. Open the trip in the planner.'; t.closedWarn = true; return; }
    var id = judging = 'line ' + (++judges);
    loadAreas().then(function (as) { if (id === judging) finder().postMessage({ id: id, areas: as, kind: t.kind, days: days.map(VEHICLES.number), was: t.days && t.days.map(VEHICLES.number), dates: days, date: days[0], line: t.line, across: straights(t), pts: [] }); }).catch(function () { judged({ id: id, on: {}, closures: {}, known: false }); });
  }
  function judged(r) {
    if (!going || r.id !== judging) return;
    var shut = [], maybe = [], own = r.seasons || { shut: [], state: [] }, t = going;
    Object.keys(r.on).forEach(function (k) { var c = r.closures[k]; if (c) { if (r.on[k] === 'shut') shut.push(c.name + (c.on ? ', closed on ' + c.on.map(said).join(' and ') : '') + ' (page read ' + said(c.read) + ')'); else maybe.push(doubt(c, 0, r.on[k])); } });
    own.shut.slice(0, 4).forEach(function (x) { shut.push((x[0] || 'a road or trail without a name') + ', by its record' + (x[1] ? ' (' + x[1].replace(/\bno @ \(?([^();]*)\)?/g, 'closed $1') + ')' : '')); });      // seasons in the road's own record: Forest Service, BLM, a state, OpenStreetMap
    if (own.shut.length > 4) shut.push('and ' + (own.shut.length - 4) + ' more');
    if (own.state.length) maybe.push('Runs along a state trail that is closed to riders today: ' + own.state.map(function (x) { return x[0]; }).join('; ') + '. Check the signs.');
    t.closed = (shut.length ? 'Closed today, on your way: ' + shut.join('; ') + '. Plan the trip again. ' : '') + maybe.join(' ') + (r.known && r.seasons || abroad(t) ? '' : ' Closures and seasons could not all be checked.' + (r.saved == null ? '' : ' ' + asOf(r.saved)));
    t.closedWarn = !!t.closed;
    tellWhere();
  }
  // The rules and alerts of parks and forests (js/permits.js) for today, on the line that is followed: some of their closures name no road the route finder knows
  function followScope(t) {
    return window.PermitCells && window.PermitCells.lines([t.line].concat(straights(t)));
  }
  function rulesToday(t, day) {
    if (!B.permits || abroad(t) || !KINDS[t.kind]) return '';
    var scope = followScope(t);
    if (!B.permits.ready(scope)) {
      if (!t.rules || Date.now() - t.rules > 60000) { t.rules = Date.now(); B.permits.load(scope).then(function () { if (going === t) tellWhere(); }, function () { t.rulesLost = true; if (going === t) tellWhere(); }); }      // tried again in a minute
      return t.rulesLost ? 'The list of permits and closures by parks and forests did not load here: closures that are told only in words, and closed ground, are not checked.' : 'Rules of parks and forests: not checked yet.';
    }
    var way = [t.line], by = B.permits.closedOn(way, t.kind, day), straight = straights(t);
    return (straight.length && B.permits.closedGround(straight, '') ? ['A straight line of this trip goes through closed ground.'] : []).concat(B.permits.tripAlerts(way, t.kind, day), by.length ? ['A closure is in force today on or close to this trip, by ' + by.join(' and ') + '. Read the rules in the planner.'] : []).join(' ');
  }
  function tellNotes() {                   // what the planner warned of, kept with the trip: also after "Carry on", and without signal
    var box = $('trip-notes'), ul = box.querySelector('ul'), all = Array.isArray(going.notes) ? going.notes.filter(function (n) { return Array.isArray(n) && typeof n[0] === 'string'; }) : [];
    box.hidden = !all.length; box.open = false; ul.textContent = '';
    box.querySelector('summary').textContent = 'Warnings from the plan (' + all.length + ')' + (going.days && real(going.days[0]) ? ', made for ' + said(going.days[0]) : '');
    all.forEach(function (n) {
      var li = el('li', n[0], 'plan-warn', ul), at = n[1] && B.permits && B.permits.link && B.permits.link(n[1]);
      if (at) { var a = el('a', 'Official page', '', li); a.href = at; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'site-link'; }
    });
  }
  function tellShut() {                    // also when the answer comes late, and again every half hour
    var day = lineDays(going.line), key = day.join(), words = abroad(going) ? ['Closures here are not known: read the signs.', false] : closuresShort(check(going.line, day)), p = $('trip-shut');
    judge();
    if (going.ruled !== key) { going.rulesSaid = day.map(function (d) { return rulesToday(going, d); }).filter(function (x, i, all) { return x && all.indexOf(x) === i; }).join(' '); going.ruled = B.permits && !B.permits.ready(followScope(going)) && !abroad(going) ? '' : key; }      // '': the list is still being asked for
    if (going.rulesSaid) words = [(going.rulesSaid + ' ' + words[0]).trim(), true];
    if (going.closed) words = [(going.closed + ' ' + words[0]).trim(), words[1] || !!going.closedWarn];
    if (p.textContent !== words[0]) p.textContent = words[0];
    p.hidden = !words[0];
    p.classList.toggle('plan-warn', words[1]);
    if (words[1] && words[0] !== warned && navigator.vibrate) navigator.vibrate(200);
    warned = words[1] ? words[0] : '';
  }
  function tellWhere() {
    if (!going) return;
    B.winterBar(goBar, null, coldNow(going), !B.winter([going.line]).length);
    tellShut();
    var big = $('trip-out'), small = $('trip-sub'), side = $('trip-side');
    if (!me) { big.textContent = 'Finding you…'; small.textContent = going.name; return; }
    var end = going.marks.length - 1, next = 1, off = going.off > Math.max(50, Math.min(200, me.within * 1.5));
    while (next < end && going.marks[next] - along < 30) next++;
    var there = end && going.marks[end] - along < Math.max(30, Math.min(60, me.within)) && !off;
    big.textContent = there ? 'You are at the end of the trip.' : miles(going.marks[next] - along) + ' to ' + letter(next) + (going.names[next] ? ', ' + going.names[next] : '');
    small.textContent = (there || next === end ? '' : miles(going.marks[end] - along) + ' to the end. ') + (Date.now() - me.when > 30000 ? 'Your position is ' + Math.round((Date.now() - me.when) / 1000) + ' seconds old. ' : '') +
      'Not turn-by-turn, and not checked on the ground: ' + (/^(CH|ON)$/.test(landOf(going.pts[0])) ? 'the signs decide.' : 'signs and the motor vehicle use map decide.');
    var words = off ? 'Off the route: it is ' + miles(going.off) + ' to the ' + SIDES[Math.round(B.math.bearing(me.at, going.on) / 45) % 8] + '.' : 'On the route.';
    if (side.textContent !== words) side.textContent = words;
    side.classList.toggle('plan-warn', off);
    if (off && wasOff === false && navigator.vibrate) navigator.vibrate(200);
    wasOff = off;
  }
  function dot() {
    var data = going && me && !document.querySelector('.maplibregl-user-location-dot') ? { type: 'FeatureCollection', features: [{ type: 'Feature', properties: {}, geometry: { type: 'Point', coordinates: me.at } }] } : NONE;
    if (map.getSource('plan-me')) map.getSource('plan-me').setData(data);
    else if (data.features.length) try {
      map.addSource('plan-me', { type: 'geojson', data: data });
      map.addLayer({ id: 'plan-me', type: 'circle', source: 'plan-me', paint: { 'circle-radius': 8, 'circle-color': '#1da1f2', 'circle-stroke-color': '#ffffff', 'circle-stroke-width': 3 } });
    } catch (e) { /* drawn with the next position */ }
  }
  $('plan-follow').addEventListener('click', function () {
    var t = whole();
    tapping(false); bar.hidden = true; quiet = false;
    B.only();
    var kept = Array.prototype.filter.call(notes.children, function (n) { return n.classList.contains('plan-warn'); }).map(function (n) { var a = n.querySelector('a'); return a ? [(n.firstChild === a ? '' : n.firstChild.textContent) || a.textContent, a.href] : [n.textContent]; });
    if (!sub.hidden && sub.classList.contains('plan-warn')) kept.unshift([sub.textContent]);
    begin({ days: routeDates(), notes: kept.concat([[words()]]), kind: cur.kind, name: called(), names: cur.pts.map(function (p) { return p.name; }), line: t.line, marks: t.marks, feats: t.feats, pts: cur.pts.map(function (p) { return { lat: p.lat, lng: p.lng }; }) });
  });
  $('trip-stop').addEventListener('click', stop);
  $('trip-plan').addEventListener('click', function () { if (open()) look(); });

  if (B.embed) return;
  try {                                  // the page was closed or reloaded on the way: offer to go on, with no signal needed
    var was = JSON.parse(window.localStorage.getItem('trip-now') || 'null');
    if (was && Array.isArray(was.line) && was.line.length > 1 && Array.isArray(was.marks) && Array.isArray(was.names) && Array.isArray(was.feats) && Array.isArray(was.pts)) {
      goBar.hidden = false;
      B.winterBar(goBar, null, coldNow(was), !B.winter([was.line]).length);
      $('trip-out').textContent = 'Carry on with ' + clean(was.name, 60) + '?';
      $('trip-sub').textContent = 'Your trip is still on this device.';
      $('trip-go').hidden = false;
      $('trip-go').addEventListener('click', function () { begin(was); });
    }
  } catch (e) { /* nothing to carry on */ }
  fromLink();
  window.addEventListener('hashchange', fromLink);
})();
