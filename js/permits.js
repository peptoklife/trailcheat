/* Trailcheat: hikes and riding places that need a permit, a pass, a timed entry or a look at the season first, and what each state asks of an
   off-highway vehicle. layers/permits.json holds the rules, each read on its official page on the day it names; tools/check_permits.py tests it. Asked for only when a trail is tapped, saved or planned, or when
   Search is used. The rule is said in the popup, in the GPX and KML files, and under a planned trip.

     B.permits.load()              a promise of the list; it fails when the list did not come, and the next call asks again
     B.permits.show(el, at, props, source, fit)   puts the rules for what was tapped into a popup, now or as soon as they are here. Until then the
                                   popup says "Closures and rules: loading", and that they could not be loaded when they do not come: never nothing
     B.permits.said(props, lines, source)   the sentences for a trail or road that runs along these lines, for a file
     B.permits.state(props, lines, source)  what the state asks of an off-highway vehicle there
     B.permits.alerts()            the places with an "alert": hours or closed ground without an outline (js/place-alerts.js)
     B.permits.trip(lines, kind, day)   the sentences for a trip by this kind of vehicle, by bicycle or on foot: for today and for the day of the trip ("2027-01-02")
     B.permits.tripAlerts(lines, kind, day)   the alerts on its way, for both days
     B.permits.closedGround(lines)  true where these lines touch ground closed to everyone (a rule with "ground")

   A place is a box, several boxes ("parts") or, for a rule about certain roads or trails, the lines themselves ("way": a trip must run along one of them, not only cross it).

   A rule with "ride" is about motor vehicles: said on motor trails, roads and motor routes, not on hiking trails, unless it has "foot" too.

   A rule may know its days: [what, words, first day, last day]. "2027-01-21", "2027-02-06" is one time: a closure is told ahead, any other kind from its first
   day, and after the last day it is gone. With "look" behind them the last day is not the agency's end but our own day to look again: from then on the words are that it was
   closed when we read the page. "01-01", "05-15" comes back every year (it may run over New Year); "04-sat1" is the first Saturday of April.
   Behind the days of a yearly closure "dry" or "longer" means that it can go on after its last day, until the road is dry or as long as the agency says: for three months the words ask to check. A place whose rules are all over has no words left. An "alert"
   may be such a list too: [[words, first day, last day], ...]; one that comes back every year is said only in its season.

   What must stay: never "you may go", never "no permit needed". A trail that is not in the list has no words from here; a list that did
   not load says so. Links go only to the hosts named here, whatever the file says. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B) return;
  var HOSTS = ['www.nps.gov', 'www.law.cornell.edu', 'www.blm.gov', 'roads.dot.ca.gov', 'azdot.gov', 'www.recreation.gov', 'www.parks.ca.gov', 'coloradosprings.gov', 'dec.ny.gov', 'www.phoenix.gov', 'www.nhstateparks.org',
    'www.visitmaroonbells.com', 'visitglenwood.com', 'havasupaireservations.com', 'gomuirwoods.com', 'sedonashuttle.com', 'www.sgwa.org', 'www.mountwashingtonavalanchecenter.org', 'mt-washington.com',
    'www.grandcountyutah.net', 'stateparks.utah.gov', 'recreation.utah.gov', 'ohv.parks.ca.gov', 'www.eldoradocounty.ca.gov', 'cpw.state.co.us', 'azstateparks.com', 'dmv.nv.gov', 'ohv.nv.gov',
    'parksandrecreation.idaho.gov', 'www.oregon.gov', 'dol.wa.gov', 'app.leg.wa.gov', 'www.oria.wa.gov', 'fwp.mt.gov', 'ridenm.dgf.nm.gov', 'dor.sd.gov', 'dmv.ny.gov', 'legislature.maine.gov', 'legislature.vermont.gov', 'www.legislature.mi.gov', 'www.dnr.state.mn.us', 'docs.legis.wisconsin.gov', 'drive.ky.gov', 'oklahoma.gov', 'www.fs.usda.gov', 'hotspringsoffroadpark.com', 'www.michigan.gov', 'wgfd.wyo.gov', 'www.wildlife.nh.gov', 'biologicaldiversity.org', 'www.azgfd.com', 'parks.nv.gov', 'trailsheaven.com', 'parks.lacounty.gov', 'dnr.wa.gov', 'gardenofgods.com', 'navajonationparks.org'];
  var LOST = 'The list of hikes with permits, timed entry and closures did not load. This hike may need a permit or be closed: check with the land manager.';
  var LOSTRIDE = 'The list of permits, passes and state rules for riding did not load. This place may need one or be closed: check with the land manager and the state.';
  var LOSTLAND = 'The list of permits, fees and closures did not load. This place may need a permit or be closed: check with the land manager.';
  var hikes = null, states = {}, asked = null, NEAR = 0.0015;      // a tap may be a little off the line

  function words(x) { return typeof x === 'string' && !!x; }
  function number(x) { return typeof x === 'number' && isFinite(x); }
  function square(b) { return Array.isArray(b) && b.length === 4 && b.every(number) && b[0] < b[2] && b[1] < b[3]; }
  function pages(l) { return !l || Array.isArray(l) && l.every(function (x) { return Array.isArray(x) && words(x[0]) && words(x[1]); }); }
  function rule(s) { return !!s && words(s.say) && words(s.by) && words(s.link) && /^\d{4}-\d\d-\d\d$/.test(s.read) && pages(s.more); }      // of a state
  function days(a, b) { return a === undefined && b === undefined || /^\d\d-(\d\d|sat1)$/.test(a) && /^\d\d-(\d\d|sat1)$/.test(b) || /^(\d{4}-\d\d-\d\d)?$/.test(a) && /^\d{4}-\d\d-\d\d$/.test(b); }
  // Where do its days stand? '' without days, 'now', 'later' (one time, not begun), 'off' (its season is not on), 'over'. The day begins with the East and ends with the
  // Pacific coast, whatever the visitor's clock is set to: rather a few hours too long than a closed place told free.
  // day: look at that day instead of now (a trip's day).
  function stage(a, b, day) {
    if (!b) return '';
    function on(hours) { return day || new Date(Date.now() - hours * 36e5).toISOString().slice(0, 10); }
    function fixed(d, y) { return d.slice(3) === 'sat1' ? d.slice(0, 3) + ('0' + (7 - new Date(Date.UTC(+y, +d.slice(0, 2) - 1, 1)).getUTCDay())).slice(-2) : d; }
    var first = on(4), last = on(8);
    if (/^\d{4}/.test(b)) return last > b ? 'over' : a && first < a ? 'later' : 'now';
    // Every year: each of the two days is judged for itself, or a closure over New Year would seem off while it is January 1 in the East and still December 31 on the coast
    return [first, last].some(function (d) {
      var from = fixed(a, d.slice(0, 4)), to = fixed(b, d.slice(0, 4)), md = d.slice(5);
      return from <= to ? md >= from && md <= to : md >= from || md <= to;
    }) ? 'now' : 'off';
  }
  // A yearly closure that may go on after its last day: is this day in the three months behind it?
  function after(r, day) {
    if (!/^(dry|longer)$/.test(r[4]) || stage(r[2], r[3], day) !== 'off') return false;
    var now = day ? Date.parse(day) : Date.now() - 8 * 36e5, end = Date.parse(new Date(now).getUTCFullYear() + '-' + r[3]);
    if (end > now) end = Date.parse(new Date(now).getUTCFullYear() - 1 + '-' + r[3]);
    return now - end < 93 * 864e5;
  }
  function beyond(r) {
    var last = new Date(Date.parse('2028-' + r[3])).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' });
    return r[4] === 'dry' ? 'Also closed after ' + last + ' until the road is dry. ' : 'It can also be closed after ' + last + '. ';
  }
  function long(d) { d = d.split('-'); return new Date(+d[0], +d[1] - 1, +d[2]).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }); }
  // The rules that still count, and the places that still have one. An order may be renewed: for a month after its end the words ask to look, and call nothing closed.
  // After our own day to look again they go on asking, until somebody has read the page.
  function current(h, day) {
    return h.rules.filter(function (r) { return stage(r[2], r[3], day) !== 'later' || r[0] === 'Closed'; }).map(function (r) {
      if (after(r, day)) return ['Check first', beyond(r) + r[1]];
      if (stage(r[2], r[3], day) !== 'over') return r;
      if (r[0] !== 'Closed') return null;
      if (r[4] === 'look') return ['Check first', 'Closed when we read the page on ' + long(h.read) + '. Check whether it has opened. What we read: ' + r[1]];
      return (day ? Date.parse(day) : Date.now()) - Date.parse(r[3]) < 31 * 864e5 && ['Check first', 'A closure here was to end on ' + long(r[3]) + '. We have not read since whether it was made longer.'];
    }).filter(Boolean);
  }
  function all(day) { return (hikes || []).filter(function (h) { return current(h).length || day && current(h, day).length; }); }
  function shut(r) { return r[0] === 'Night' || r[0] === 'Closed' && !/^(later|off)$/.test(stage(r[2], r[3])); }
  // Who a closure is for, where it is not for everyone on foot too: never a bare "Closed". whom: the rule's own words, where the order excepts some vehicles or people
  function whom(h) { return h.whom ? ' to ' + h.whom : !h.ride || h.foot ? '' : h.bike ? ' to vehicles' : ' to motor vehicles'; }
  function ruleLabel(r, h) {
    var s = r[0] === 'Closed' && r[2] !== undefined ? stage(r[2], r[3]) : '', to = whom(h);
    return s === 'now' ? 'Closed now' + to : s === 'off' ? 'Closed part of the year' + to : s === 'later' ? 'Closes' + to + (to ? ' on ' : ' ') + long(r[2]) : r[0] + (/^Closed/.test(r[0]) ? to : '');
  }
  // The rules of a place for a trip: today's, and what is different on its day. Only a closure whose days are known is called closed on a day.
  function planned(h, day) {
    var today = new Date(Date.now() - 8 * 36e5).toISOString().slice(0, 10), same = !day || day <= today, on = same ? 'today' : 'on ' + long(day);
    return h.rules.map(function (r) {
      var now = stage(r[2], r[3]), then = same ? now : stage(r[2], r[3], day), one = { rules: [r], read: h.read };
      if (then === 'over' && same) return current(one);
      if (then === 'over' && r[4] === 'look' && now === 'now') return [['Closed today', r[1]], ['Check first for ' + long(day), 'We read this on ' + long(h.read) + '. Check whether it has opened by then.']];
      if (then === 'over') return (now !== 'over' && now !== 'later' ? [[r[0] + ' today', r[1]]] : []).concat(current(one, day).map(function (x) { return [x[0] + ' for ' + long(day), x[1]]; }));
      if (after(r, same ? undefined : day)) return [['Check first' + (same ? '' : ' for ' + long(day)), beyond(r) + r[1]]];
      if (!r[3]) return [[r[0] === 'Closed' && !h.ground ? 'Closure without dates' : r[0], r[1]]];
      if (r[0] !== 'Closed') return then === 'later' ? [] : [[r[0] + (then === 'off' ? ' part of the year' : r[3].length > 9 ? ' until ' + long(r[3]) : ' ' + on), r[1]]];
      return [[then === 'now' ? 'Closed ' + on : now === 'now' ? 'Closed today' : then === 'off' ? 'Closed part of the year' : 'Closes ' + long(r[2]), r[1]]];
    }).reduce(function (a, b) { return a.concat(b); }, []);
  }
  function alert(h, day) {
    if (typeof h.alert === 'string') return h.rules.some(function (r) { return stage(r[2], r[3], day) !== 'over'; }) ? h.alert : '';
    return (h.alert || []).filter(function (a) { return !/^(over|off)$/.test(stage(a[1], a[2], day)) || after([0, 0, a[1], a[2], a[3]], day); }).map(function (a) { return (after([0, 0, a[1], a[2], a[3]], day) ? 'Check first: ' + beyond([0, 0, a[1], a[2], a[3]]) : '') + a[0]; }).join(' ');
  }
  function sound(h) {
    return !!h && Array.isArray(h.names) && h.names.length > 0 && h.names.every(words) && square(h.box) && [h.ride, h.foot, h.bike, h.along, h.trails, h.water, h.ground].every(function (x) { return x === undefined || x === 1; }) && (!h.parts || Array.isArray(h.parts) && h.parts.length > 0 && h.parts.every(square)) &&
      Array.isArray(h.rules) && h.rules.length > 0 && h.rules.every(function (r) { return Array.isArray(r) && words(r[0]) && words(r[1]) && days(r[2], r[3]) && (r[4] === undefined || r[4] === 'look' || /^(dry|longer)$/.test(r[4]) && r[3].length === 5); }) && [h.way, h.clear].every(function (l) { return !l || Array.isArray(l) && l.length > 0 && l.every(function (w) { return Array.isArray(w) && w.length > 1 && w.every(function (q) { return Array.isArray(q) && number(q[0]) && number(q[1]); }); }); }) && (h.whom === undefined || words(h.whom)) &&
      words(h.by) && words(h.area) && /^\d{4}-\d\d-\d\d$/.test(h.read) && (h.from === undefined || words(h.from)) && (h.alert === undefined || words(h.alert) || Array.isArray(h.alert) && h.alert.length > 0 && h.alert.every(function (a) { return Array.isArray(a) && words(a[0]) && days(a[1], a[2]); })) && [h.alertfor, h.clearfor].every(function (l) { return !l || Array.isArray(l) && l.every(words); }) && (!h.marks || Array.isArray(h.marks) && h.marks.every(function (m) { return Array.isArray(m) && number(m[0]) && number(m[1]) && words(m[2]); })) && [h.not, h.long, h.land].every(function (l) { return !l || Array.isArray(l) && l.every(words); }) && pages(h.more) &&
      (!h.aka || Array.isArray(h.aka) && h.aka.every(function (a) { return Array.isArray(a) && words(a[0]) && number(a[1]) && number(a[2]); }));
  }
  function load() {
    if (hikes) return Promise.resolve(hikes);
    if (asked) return asked;
    asked = B.readJSON('layers/permits.json').then(function (d) {
      if (!d || d.v !== 1 || !Array.isArray(d.hikes) || !d.hikes.length || !d.hikes.every(sound) || !d.states || !Object.keys(d.states).length || !Object.keys(d.states).every(function (c) { return rule(d.states[c]); })) throw new Error('permits');
      hikes = d.hikes; states = d.states;
      document.dispatchEvent(new Event('bcm:permits'));
      return hikes;
    });
    asked.catch(function () { asked = null; });
    return asked;
  }

  // ---- Which rules are meant
  function inBox(b, at, d) { return at[0] >= b[0] - d && at[0] <= b[2] + d && at[1] >= b[1] - d && at[1] <= b[3] + d; }
  function boxes(h) { return h.parts || [h.box]; }      // a long or slanting place is held by several boxes
  function off(q, w) {      // metres from a point to a line, on ground as flat as a map is here
    var k = Math.cos(q[1] * Math.PI / 180) * 111320, best = Infinity;
    for (var i = 1; i < w.length; i++) {
      var ax = (w[i - 1][0] - q[0]) * k, ay = (w[i - 1][1] - q[1]) * 111320, dx = (w[i][0] - q[0]) * k - ax, dy = (w[i][1] - q[1]) * 111320 - ay, n = dx * dx + dy * dy;
      var t = n ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / n)) : 0;
      best = Math.min(best, Math.hypot(ax + t * dx, ay + t * dy));
    }
    return best;
  }
  function away(h, q) { return inBox(h.box, q, NEAR) ? Math.min.apply(null, h.way.map(function (w) { return off(q, w); })) : Infinity; }
  function here(h, at) { return h.way ? away(h, at) < 160 : boxes(h).some(function (b) { return inBox(b, at, NEAR); }); }
  function inside(h, x) { return h.way ? h.way.some(function (w) { return touches(x, w); }) : boxes(h).some(function (b) { return x[0] <= b[2] && x[2] >= b[0] && x[1] <= b[3] && x[3] >= b[1]; }); }
  // Ground or a road the order leaves out ("clear", for every trip or for the kinds in "clearfor"): a trip there is not told of the closure beside it
  function spared(h, at, kind) {
    if (!h.clear || h.clearfor && h.clearfor.indexOf(kind) < 0) return false;
    var d = Math.min.apply(null, h.clear.map(function (w) { return off(at, w); }));
    return d < 30 && (!h.way || d <= away(h, at) + 3);
  }
  function along(a, b, h, at) {      // does this step of the trip go the way the road goes there (within 30 degrees)?
    var k = Math.cos(at[1] * Math.PI / 180), dx = (b[0] - a[0]) * k, dy = b[1] - a[1], best = Infinity, same = false;
    h.way.forEach(function (w) {
      for (var i = 1; i < w.length; i++) {
        var d = off(at, [w[i - 1], w[i]]), x = (w[i][0] - w[i - 1][0]) * k, y = w[i][1] - w[i - 1][1];
        var goes = Math.abs(dx * x + dy * y) >= 0.866 * Math.hypot(dx, dy) * Math.hypot(x, y);
        if (d < best - 1 || d < best + 1 && goes) { same = goes; best = Math.min(best, d); }
      }
    });
    return same;
  }
  // Which of these places does a trip come through? One that is a road counts where the trip runs along it for 40 m or more, however long the rest of the trip is (a shorter trip: for most of it): every
  // step belongs to the nearest such road within 60 m (the agencies' lines and the trip's roads lie a little apart). Crossing it, or a single point on it, is not enough.
  function met(list, lines, kind) {
    var ways = list.filter(function (h) { return h.way && lines.some(function (l) { return l.some(function (q, i) { return inBox(h.box, q, NEAR) || i && touches(h.box, [l[i - 1], q]); }); }); });
    var sum = ways.map(function () { return 0; }), whole = 0;
    if (ways.length) lines.forEach(function (l) {
      l.forEach(function (q, i) {
        var o = i ? l[i - 1] : q, m = i ? Math.hypot((q[0] - o[0]) * Math.cos(q[1] * Math.PI / 180), q[1] - o[1]) * 111320 : 0, n = Math.min(8000, Math.ceil(m / 10));
        whole += m;      // one point alone is no way along a road
        for (var k = 0; k < n; k++) {
          var t = (k + 0.5) / n, at = [o[0] + (q[0] - o[0]) * t, o[1] + (q[1] - o[1]) * t], d = ways.map(function (h) { return spared(h, at, kind) ? Infinity : away(h, at); }), min = Math.min.apply(null, d);
          if (min > 60) continue;
          d.forEach(function (x, j) { if (x <= min + 6 && along(o, q, ways[j], at)) sum[j] += m / n; });
        }
      });
    });
    return list.filter(function (h) { return h.way ? ways.indexOf(h) >= 0 && sum[ways.indexOf(h)] > 0 && sum[ways.indexOf(h)] >= Math.min(39.9, whole * 0.6) : lines.some(function (l) { return meets(h, l) && (!h.clear || strays(h, l, kind)); }); });
  }
  function strays(h, l, kind) {      // is a step of this line in the closed boxes and not on what the order leaves out?
    return l.some(function (q, i) {
      var o = i ? l[i - 1] : q, n = Math.min(8000, Math.max(1, Math.ceil(Math.hypot((q[0] - o[0]) * Math.cos(q[1] * Math.PI / 180), q[1] - o[1]) * 11132)));
      for (var k = 0; k <= n; k++) {
        var at = [o[0] + (q[0] - o[0]) * k / n, o[1] + (q[1] - o[1]) * k / n];
        if (boxes(h).some(function (b) { return inBox(b, at, 0); }) && !spared(h, at, kind)) return true;
      }
      return false;
    });
  }
  // Is this a line for motor vehicles, by its layer and its record?
  function motor(source, p) { return /^(mvum_roads|mvum_trails|roads_added)$/.test(source) || source === 'trails' && !!(p.motor || p.vehicle); }
  // Open ground, wilderness too, goes by the names in "land"; a lake or creek is meant only by a rule with "water".
  function ground(source) { return /^(land|wilderness|lakes|creeks)$/.test(source); }
  function grounds(h, p, source) { return /^(lakes|creeks)$/.test(source) ? !!h.water : !!h.land && h.land.indexOf(p.name || p.kind) >= 0; }
  // Is a rule about this kind of line? Hiking rules are for trails without motor vehicles.
  function about(h, rides) { return rides ? !!h.ride : !h.ride || !!(h.foot || h.bike || h.lines); }
  // A rule about a riding place's trails ("trails") is not said on the roads and streets between them.
  function kinds(h, source) { return !h.trails || !/^(mvum_roads|roads_added)$/.test(source); }
  function called(h, p, search) {
    var mine = [p.name, p.part, p.also, p.id].filter(Boolean).map(String).map(B.bare);      // a route goes by its number too
    function starts(n) { n = B.bare(n); return mine.some(function (m) { return m === n || m.indexOf(n + ' ') === 0; }); }
    if ((h.not || []).some(starts)) return false;
    return h.names.concat(search ? (h.aka || []).map(function (a) { return a[0]; }) : []).some(function (n) {
      if (n === '*') return !search && (!h.wild || !!p.wilderness) && (!!h.ground || !(h.ride && p.kind === 'main'));      // not the highways through a riding place
      return starts(n);
    });
  }
  function touches(b, line) {              // does the line come into the box? Long straight pieces are walked in short steps
    return line.some(function (p, i) {
      if (inBox(b, p, 0)) return true;
      if (!i) return false;
      var q = line[i - 1], n = Math.min(2000, Math.ceil(Math.max(Math.abs(p[0] - q[0]), Math.abs(p[1] - q[1])) / 0.0005));
      for (var k = 1; k < n; k++) if (inBox(b, [q[0] + (p[0] - q[0]) * k / n, q[1] + (p[1] - q[1]) * k / n], 0)) return true;
      return false;
    });
  }
  function crosses(b, p, q) {              // does the straight piece from p to q touch the box itself? No steps, so no corner is missed
    var from = 0, to = 1;
    return [0, 1].every(function (i) {
      var d = q[i] - p[i], lo = b[i] - p[i], hi = b[i + 2] - p[i];
      if (!d) return lo <= 0 && hi >= 0;
      from = Math.max(from, Math.min(lo / d, hi / d)); to = Math.min(to, Math.max(lo / d, hi / d));
      return from <= to;
    });
  }
  function meets(h, line) {
    return h.way ? line.some(function (q) { return away(h, q) < 60; }) : boxes(h).some(function (b) {
      return h.ground ? line.some(function (p, i) { return crosses(b, i ? line[i - 1] : p, p); }) : touches(b, line);
    });
  }
  function ruled(lines) {      // the rules of every state these lines come through
    var seen = {}, out = [];
    lines.forEach(function (l) {
      var last = null;
      l.forEach(function (q, i) {
        if (last && i < l.length - 1 && Math.abs(q[0] - last[0]) + Math.abs(q[1] - last[1]) < 0.02) return;      // about a mile
        last = q;
        B.statesAt(q).forEach(function (c) {
          if (seen[c.code]) return;
          seen[c.code] = 1;
          var s = stateRule(c);
          out.push('State rule: ' + s.say + (s.link ? ' ' + age(s) + (link(s.link) ? ' ' + s.link : '') : ''));
        });
      });
    });
    return out;
  }
  function date(h) { var d = h.read.split('-'); return new Date(+d[0], +d[1] - 1, +d[2]); }
  function day(h) { return date(h).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }); }
  function age(h) {
    return (h.from || 'Read on the official page on ' + day(h) + '.') +      // from: whose words, where it was not simply an official page
       (Date.now() - date(h) > 120 * 864e5 ? ' That is more than four months ago, so it may be out of date.' : '') + ' Rules change: check the official page before you go.';
  }
  function link(url) {
    var m = /^https:\/\/([a-z0-9.-]+)\//.exec(url || '');
    return m && HOSTS.indexOf(m[1]) >= 0 ? url : '';
  }
  // What the states here ask of an off-highway vehicle. A state whose page could not be read says that, and never nothing.
  function stateRule(c) {
    var s = Object.prototype.hasOwnProperty.call(states, c.code) && states[c.code];
    return s || { say: 'What ' + c.name + ' asks of an off-highway vehicle could not be read on an official page. Ask the state which registration, sticker or permit yours needs.' };
  }
  function rides(source, p) {      // a line people ride an off-highway vehicle on, not every street
    if (/^CH/.test(p.src || '')) return false;
    return source === 'roads_added' ? !!(p.open || p.via || /^BLM/.test(p.note || '')) : motor(source, p);
  }
  function sentence(h, rules) { return (rules || current(h)).map(function (r) { return r[0] + (/^Closed/.test(r[0]) ? whom(h) : /^Closure/.test(r[0]) ? whom(h).replace(' to ', ' for ') : '') + (r[0] === 'Closed' && stage(r[2], r[3]) === 'later' ? ' from ' + long(r[2]) : '') + ': ' + r[1]; }).join(' ') + ' ' + age(h) + (link(h.link) ? ' ' + h.link : ''); }

  // ---- The popup
  function line(box, k, v) {
    var p = document.createElement('p'), b = document.createElement('strong');
    b.textContent = k + ': ';
    p.append(b, v);
    box.appendChild(p);
  }
  function proof(box, h, once) {      // the day it was read, and its pages. once: another rule below says the same day
    var small = document.createElement('p');
    small.className = 'permit-read';
    small.textContent = age(h);
    if (!once) box.appendChild(small);
    [['Official page: ' + h.by, h.link]].concat(h.more || []).forEach(function (l) {
      if (!link(l[1])) return;
      var a = document.createElement('a');
      a.href = l[1]; a.textContent = l[0]; a.rel = 'noopener noreferrer'; a.target = '_blank'; a.className = 'site-link';
      box.appendChild(a);
    });
  }
  function fill(box, found) {
    box.textContent = '';
    box.className = 'permit';
    var all = document.createElement('details'), title = document.createElement('summary');
    title.textContent = 'Sources and date';
    all.appendChild(title);
    found.forEach(function (h, i) {
      current(h).forEach(function (r) {
        // Only these two price lists have a hand-written summary. Always show access rules in full.
        if (r[0] === 'Fee' && (h.id === 'sand-flats' || h.id === 'st-anthony')) {
          line(box, r[0], h.id === 'sand-flats' ? 'A pass is required. Only the federal Access pass is accepted. No state park passes.' : 'Day use costs $10 a day. Camping fees vary.');
          title.textContent = 'Prices, sources and date';
          line(all, r[0], r[1]);
        } else line(box, ruleLabel(r, h), r[1]);
      });
      proof(all, h, found.slice(i + 1).some(function (x) { return x.read === h.read; }));
    });
    box.appendChild(all);
  }
  function fillState(box, at) {
    box.textContent = '';
    box.className = 'permit permit-state';
    B.statesAt([at.lng, at.lat]).forEach(function (c) {
      var s = stateRule(c);
      line(box, 'State rule', s.say);
      if (s.link) proof(box, s);
    });
    if (!box.firstChild) box.remove();
  }
  // The list is not here yet: say so at once, then fill in, or say that it did not come. A list that comes later still (another tap or Search asked again) fills in too.
  function wait(el, lost, then, fit, box) {
    var title = el.querySelector('h3');
    if (!box) {
      box = document.createElement('div');
      box.setAttribute('role', 'status');
      if (title && title.parentNode === el) title.after(box); else el.prepend(box);
    }
    function say(what) { box.textContent = ''; box.className = 'permit'; line(box, 'Closures and rules', what); }
    function fitted() { if (fit && el.isConnected) fit(); }
    function come() { then(box); fitted(); }
    say('loading\u2026');
    load().then(come, function () {
      say('could not be loaded. ' + lost.replace(/^.*? did not load\. /, ''));
      document.addEventListener('bcm:permits', come, { once: true });
      fitted();
    });
  }
  function driving(source, p) {
    return motor(source, p) || source === 'search' && /^(Motor|4x4|ATV|UTV|Bicycle and motorcycle|Forest road|BLM route|Riding place)/.test(p.kind || '');
  }
  function needsState(source, p) {
    if (source === 'search') return driving(source, p);
    if (source === 'land') return /an open riding area$|State Vehicular Recreation Area$/.test(p.name || '');
    return rides(source, p) || source === 'sites' && p.icon === 'siteOhv';
  }
  function matches(h, at, p, source) {
    var search = source === 'search', drives = driving(source, p), spot = [at.lng, at.lat];
    var walks = search && /^(Hiking|Bicycle) trail/.test(p.kind || '');
    if (h.ground && here(h, spot)) return true;      // closed to everyone: the place itself answers, whatever was tapped there and whatever is switched off
    if (!search && !/^(trails|mvum_roads|mvum_trails|roads_added|sites)$/.test(source) && !ground(source)) return false;
    if ((search ? drives || walks : source !== 'sites' && !ground(source)) && !about(h, drives)) return false;
    if (!kinds(h, source)) return false;
    // A long trail known by one point: named in the rule itself, in its own square.
    if (search && !p.box && h.area === p.area && (h.long || []).some(function (n) { return B.bare(n) === B.bare(p.name || ''); })) return true;
    if (p.box && search ? inside(h, p.box) && called(h, p, true) : here(h, spot) && (ground(source) ? grounds(h, p, source) : called(h, p, search))) return true;
    // A Search pin gets the rules for everything around its point, as a tap there does: on a road or trail those with "*", on another pin those for the ground.
    return search && here(h, spot) && (drives || walks ? h.names.indexOf('*') >= 0 && called(h, p, false) : !!h.land && !/^(Town or place|Road or street|Airport)/.test(p.kind || ''));
  }
  // source: the layer tapped, or 'search' for a pin that Search set (props.kind: what Search calls it; props.box: the ground of a long trail)
  function show(el, at, props, source, fit) {
    var p = props || {}, search = source === 'search';
    if (/^CH/.test(p.src || '')) return;      // Ontario's rules are in js/ontario.js
    if (!/^(trails|mvum_roads|mvum_trails|roads_added|sites|search)$/.test(source) && !ground(source)) {      // no rule is about this but one for closed ground, and until the list is here nobody can say so
      var only = function (box) { var g = all().filter(function (h) { return matches(h, at, p, source); }); if (g.length) fill(box, g); else box.remove(); };
      if (!hikes) { wait(el, LOSTLAND, only, fit); return; }
      var first = document.createElement('div'), head = el.querySelector('h3');
      first.setAttribute('role', 'status');
      if (head && head.parentNode === el) head.after(first); else el.prepend(first);
      only(first);
      return;
    }
    var drives = driving(source, p);
    var actual = search && el._source, tapped = el._props || {};
    var state = needsState(source, p) || actual && needsState(actual, tapped);
    var below = document.createElement('div');      // the state's rule: last, it is the same everywhere in the state
    var hike = source === 'trails' && !drives || (search ? !drives && !/^(Town or place|Road or street|Airport)/.test(p.kind || '') : p.icon === 'siteTrailhead');
    var box = document.createElement('div'), title = el.querySelector('h3');
    box.setAttribute('role', 'status');
    function tell() {
      // A search name may be an alias. Keep the rules for the feature under the pin too.
      var found = all().filter(function (h) { return matches(h, at, p, source) || actual && matches(h, at, tapped, actual); });
      if (found.length) fill(box, found); else box.remove();
      if (state) fillState(below, at);
    }
    if (title && title.parentNode === el) title.after(box); else el.prepend(box);
    if (state) el.appendChild(below);
    if (hikes) { tell(); return; }
    wait(el, state || drives ? LOSTRIDE : hike ? LOST : LOSTLAND, tell, fit, box);
  }

  // Does a rule of the place itself tell a closure or closed hours on Forest Service ground at this spot? Then "not known here" is said of the other orders only (js/forest-orders.js).
  function closes(el, at) {
    var p = el._props || {}, source = el._source;
    return !!source && all().some(function (h) {
      return /National Forest|Forest Service/.test(h.by) && current(h).some(shut) &&
        (matches(h, at, p, source) || el._search && matches(h, at, el._search, 'search'));
    });
  }

  // Short labels for rules whose exceptions need the full card.
  var shortRules = {
    'angels-landing': 'Permit for the chains section',
    'half-dome': 'Permit past the subdome when cables are up',
    'narrows': 'High water closures · Permit for top-down hikes',
    'white-rim': 'Day-use permit · No ATVs or UTVs',
    'sand-flats': 'Entrance fee · Check pass rules',
    'imperial-sand-dunes': 'Vehicle permit October 1 to April 15'
  };
  function summary(p, area) {
    if (!hikes) return null;
    var at = { lng: p[2], lat: p[3] }, props = { name: p[0], kind: p[1], area: area };
    var found = all().filter(function (h) { return matches(h, at, props, 'search'); });
    if (!found.length) return null;
    var id = found[0].id, rules = [];
    function label(text) {
      var canonical = found[0].names.length === 1 ? found[0].names[0] : '';
      return { id: id, text: text, canonical: canonical === '*' ? '' : B.bare(canonical) };
    }
    for (var i = 0; i < found.length; i++) {
      var active = current(found[i]);
      rules = rules.concat(active);
      var closed = active.find(shut);
      if (closed && closed[3]) return label(ruleLabel(closed, found[i]));
    }
    if (shortRules[id] && found.length === 1) return label(shortRules[id]);
    var order = ['Closed', 'Night', 'Permit', 'Season', 'Hours', 'Fee'];
    for (var n = 0; n < order.length; n++) {
      var r = rules.find(function (rule) { return rule[0] === order[n]; });
      if (!r) continue;
      var text = r[1];
      if (text.length <= 90) return label(text);
      if (r[0] === 'Closed') return label('Closure details on the card');
      return label(r[0] + ' details on the card');
    }
    return label('Read the local rules');
  }
  // walk: why the road is closed to vehicles, for a trip on foot (above)
  function goes(h, kind) { return kind === 'foot' || kind === 'bicycle' ? !h.ride || !!h.foot || !!h.bike && kind === 'bicycle' : !!h.ride || !!h.road; }

  B.permits = {
    summary: summary, closes: closes, link: link,
    lost: LOST, lostRide: LOSTRIDE, motor: motor, rides: rides, ready: function () { return !!hikes; }, load: load, show: show,
    said: function (props, lines, source) {
      return all().filter(function (h) { return about(h, motor(source, props)) && kinds(h, source) && called(h, props, false) && lines.some(function (l) { return meets(h, l); }); }).map(function (h) { return sentence(h); });
    },
    state: function (props, lines, source) { return hikes && rides(source, props) ? ruled(lines) : []; },
    alerts: function () { return (hikes || []).filter(function (h) { return alert(h); }).map(function (h) { return { id: h.id, say: alert(h), boxes: boxes(h), marks: h.marks || [], along: !!h.along }; }); },
    // On foot or by bicycle: only the alerts that are meant for them too ("alertfor")
    tripAlerts: function (lines, kind, day) {
      var out = [];
      met((hikes || []).filter(function (h) { return h.alert && (!/^(foot|bicycle)$/.test(kind) || (h.alertfor || []).indexOf(kind) >= 0); }), lines, kind).forEach(function (h) {
        [alert(h), day ? alert(h, day) : ''].forEach(function (a) { if (a && out.indexOf(a) < 0) out.push(a); });
      });
      return out;
    },
    // Do these lines touch ground closed to everyone? Then a file says it at the start of the track's name
    closedGround: function (lines) { return all().some(function (h) { return !!h.ground && lines.some(function (l) { return meets(h, l); }); }); },
    // A trip has no trail names to go by, only its way: every rule whose ground it touches is said. With a motor, those about riding and about
    // the road; by bicycle or on foot, those about hiking, and of the riding places those that ask it of everyone.
    trip: function (lines, kind, day) {
      function asks(h) {      // a road closed to vehicles for damage or danger, and nothing said about walkers: they are told to ask, not that it is closed to them
        return kind === 'foot' && !!h.walk && !goes(h, kind) && h.rules.some(function (r) { return r[0] === 'Closed' && [undefined, day].some(function (d) { return /^(now)?$/.test(stage(r[2], r[3], d)); }); });
      }
      return met(all(day).filter(function (h) { return goes(h, kind) || asks(h); }), lines, kind).map(function (h) {
        return 'On or close to this trip, ' + h.by + '. ' + sentence(h, goes(h, kind) ? planned(h, day) : [['Check first', 'Closed to vehicles because of ' + h.walk + '. The page does not say whether you may walk there: ask first.']]);
      })
        .concat(hikes && /^(atv|utv|motorcycle)$/.test(kind) ? ruled(lines) : []);
    }
  };
})();
