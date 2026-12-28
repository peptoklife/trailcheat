/* Trailcheat: hikes and riding places that need a permit, a pass, a timed entry or a look at the season first, and what each state asks of an
   off-highway vehicle. layers/permits.json holds the rules, each read on its official page on the day it names; tools/check_permits.py tests it. Asked for only when a trail is tapped, saved or planned, or when
   Search is used. The rule is said in the popup, in the GPX and KML files, and under a planned trip.

     B.permits.load()              a promise of the list; it fails when the list did not come, and the next call asks again
     B.permits.show(el, at, props, source, fit)   puts the rules for what was tapped into a popup, now or as soon as they are here. Until then the
                                   popup says "Closures and rules: loading", and that they could not be loaded when they do not come: never nothing
     B.permits.said(props, lines, source)   the sentences for a trail or road that runs along these lines, for a file
     B.permits.state(props, lines, source)  what the state asks of an off-highway vehicle there
     B.permits.alerts()            the places with an "alert": hours or closed ground without an outline (js/place-alerts.js)
     B.permits.trip(lines, kind)   the sentences for a trip by this kind of vehicle, by bicycle or on foot

   A rule with "ride" is about motor vehicles: said on motor trails, roads and motor routes, not on hiking trails, unless it has "foot" too.

   What must stay: never "you may go", never "no permit needed". A trail that is not in the list has no words from here; a list that did
   not load says so. Links go only to the hosts named here, whatever the file says. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B) return;
  var HOSTS = ['www.nps.gov', 'www.blm.gov', 'www.recreation.gov', 'www.parks.ca.gov', 'coloradosprings.gov', 'dec.ny.gov', 'www.phoenix.gov', 'www.nhstateparks.org',
    'www.visitmaroonbells.com', 'visitglenwood.com', 'havasupaireservations.com', 'gomuirwoods.com', 'sedonashuttle.com', 'www.sgwa.org', 'www.mountwashingtonavalanchecenter.org', 'mt-washington.com',
    'www.grandcountyutah.net', 'stateparks.utah.gov', 'recreation.utah.gov', 'ohv.parks.ca.gov', 'www.eldoradocounty.ca.gov', 'cpw.state.co.us', 'azstateparks.com', 'dmv.nv.gov', 'ohv.nv.gov',
    'parksandrecreation.idaho.gov', 'www.oregon.gov', 'dol.wa.gov', 'app.leg.wa.gov', 'www.oria.wa.gov', 'fwp.mt.gov', 'ridenm.dgf.nm.gov', 'dor.sd.gov', 'dmv.ny.gov', 'legislature.maine.gov', 'legislature.vermont.gov', 'www.legislature.mi.gov', 'www.dnr.state.mn.us', 'docs.legis.wisconsin.gov', 'drive.ky.gov', 'oklahoma.gov', 'www.fs.usda.gov', 'hotspringsoffroadpark.com', 'www.michigan.gov', 'biologicaldiversity.org', 'www.azgfd.com', 'parks.nv.gov', 'trailsheaven.com', 'parks.lacounty.gov', 'dnr.wa.gov', 'gardenofgods.com', 'navajonationparks.org'];
  var LOST = 'The list of hikes with permits, timed entry and closures did not load. This hike may need a permit or be closed: check with the land manager.';
  var LOSTRIDE = 'The list of permits, passes and state rules for riding did not load. This place may need one or be closed: check with the land manager and the state.';
  var LOSTLAND = 'The list of permits, fees and closures did not load. This place may need a permit or be closed: check with the land manager.';
  var hikes = null, states = {}, asked = null, NEAR = 0.0015;      // a tap may be a little off the line

  function words(x) { return typeof x === 'string' && !!x; }
  function number(x) { return typeof x === 'number' && isFinite(x); }
  function square(b) { return Array.isArray(b) && b.length === 4 && b.every(number) && b[0] < b[2] && b[1] < b[3]; }
  function pages(l) { return !l || Array.isArray(l) && l.every(function (x) { return Array.isArray(x) && words(x[0]) && words(x[1]); }); }
  function rule(s) { return !!s && words(s.say) && words(s.by) && words(s.link) && /^\d{4}-\d\d-\d\d$/.test(s.read) && pages(s.more); }      // of a state
  function sound(h) {
    return !!h && Array.isArray(h.names) && h.names.length > 0 && h.names.every(words) && square(h.box) && [h.ride, h.foot, h.bike, h.along, h.trails, h.water].every(function (x) { return x === undefined || x === 1; }) && (!h.parts || Array.isArray(h.parts) && h.parts.length > 0 && h.parts.every(square)) &&
      Array.isArray(h.rules) && h.rules.length > 0 && h.rules.every(function (r) { return Array.isArray(r) && words(r[0]) && words(r[1]); }) &&
      words(h.by) && words(h.area) && /^\d{4}-\d\d-\d\d$/.test(h.read) && [h.from, h.alert].every(function (x) { return x === undefined || words(x); }) && (!h.marks || Array.isArray(h.marks) && h.marks.every(function (m) { return Array.isArray(m) && number(m[0]) && number(m[1]) && words(m[2]); })) && [h.not, h.long, h.land].every(function (l) { return !l || Array.isArray(l) && l.every(words); }) && pages(h.more) &&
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
  // Is this a line for motor vehicles, by its layer and its record?
  function motor(source, p) { return /^(mvum_roads|mvum_trails|roads_added)$/.test(source) || source === 'trails' && !!(p.motor || p.vehicle); }
  // Open ground, wilderness too, goes by the names in "land"; a lake or creek is meant only by a rule with "water".
  function ground(source) { return /^(land|wilderness|lakes|creeks)$/.test(source); }
  function grounds(h, p, source) { return /^(lakes|creeks)$/.test(source) ? !!h.water : !!h.land && h.land.indexOf(p.name || p.kind) >= 0; }
  // Is a rule about this kind of line? Hiking rules are for trails without motor vehicles.
  function about(h, rides) { return rides ? !!h.ride : !h.ride || !!h.foot; }
  // A rule about a riding place's trails ("trails") is not said on the roads and streets between them.
  function kinds(h, source) { return !h.trails || !/^(mvum_roads|roads_added)$/.test(source); }
  function called(h, p, search) {
    var mine = [p.name, p.part, p.also].filter(Boolean).map(B.bare);
    function starts(n) { n = B.bare(n); return mine.some(function (m) { return m === n || m.indexOf(n + ' ') === 0; }); }
    if ((h.not || []).some(starts)) return false;
    return h.names.concat(search ? (h.aka || []).map(function (a) { return a[0]; }) : []).some(function (n) {
      if (n === '*') return !search && (!h.wild || !!p.wilderness) && !(h.ride && p.kind === 'main');      // not the highways through a riding place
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
  function meets(h, line) { return boxes(h).some(function (b) { return touches(b, line); }); }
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
  function sentence(h) { return h.rules.map(function (r) { return r[0] + ': ' + r[1]; }).join(' ') + ' ' + age(h) + (link(h.link) ? ' ' + h.link : ''); }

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
      h.rules.forEach(function (r) {
        // Only these two price lists have a hand-written summary. Always show access rules in full.
        if (r[0] === 'Fee' && (h.id === 'sand-flats' || h.id === 'st-anthony')) {
          line(box, r[0], h.id === 'sand-flats' ? 'A pass is required. Only the federal Access pass is accepted. No state park passes.' : 'Day use costs $10 a day. Camping fees vary.');
          title.textContent = 'Prices, sources and date';
          line(all, r[0], r[1]);
        } else line(box, r[0], r[1]);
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
    var search = source === 'search', drives = driving(source, p);
    var walks = search && /^(Hiking|Bicycle) trail/.test(p.kind || '');
    if (!search && !/^(trails|mvum_roads|mvum_trails|roads_added|sites)$/.test(source) && !ground(source)) return false;
    if ((search ? drives || walks : source !== 'sites' && !ground(source)) && !about(h, drives)) return false;
    if (!kinds(h, source)) return false;
    // A long trail known by one point: named in the rule itself, in its own square.
    if (search && !p.box && h.area === p.area && (h.long || []).some(function (n) { return B.bare(n) === B.bare(p.name || ''); })) return true;
    if (!boxes(h).some(function (b) { return p.box && search ? p.box[0] <= b[2] && p.box[2] >= b[0] && p.box[1] <= b[3] && p.box[3] >= b[1] : inBox(b, [at.lng, at.lat], NEAR); })) return false;
    if (ground(source)) return grounds(h, p, source);
    return called(h, p, search) || search && (drives || walks) && h.names.indexOf('*') >= 0 && called(h, p, false);
  }
  // source: the layer tapped, or 'search' for a pin that Search set (props.kind: what Search calls it; props.box: the ground of a long trail)
  function show(el, at, props, source, fit) {
    var p = props || {}, search = source === 'search';
    if (/^CH/.test(p.src || '')) return;      // Ontario's rules are in js/ontario.js
    if (!/^(trails|mvum_roads|mvum_trails|roads_added|sites|search)$/.test(source) && !ground(source)) {      // no rule is about this, but until the list is here nobody can say so
      if (!hikes) wait(el, LOSTLAND, function (box) { box.remove(); }, fit);
      return;
    }
    var drives = driving(source, p);
    var actual = search && el._source, tapped = el._props || {};
    var state = needsState(source, p) || actual && needsState(actual, tapped);
    var below = document.createElement('div');      // the state's rule: last, it is the same everywhere in the state
    var hike = source === 'trails' && !drives || (search ? !drives && !/^(Town or place|Road or street|Airport)/.test(p.kind || '') : p.icon === 'siteTrailhead');
    var box = document.createElement('div'), title = el.querySelector('h3');
    box.setAttribute('role', 'status');
    function here() {
      // A search name may be an alias. Keep the rules for the feature under
      // the pin too, including wildcard, land and water records.
      var found = hikes.filter(function (h) {
        return matches(h, at, p, source) || actual && matches(h, at, tapped, actual);
      });
      if (found.length) fill(box, found); else box.remove();
      if (state) fillState(below, at);
    }
    if (title && title.parentNode === el) title.after(box); else el.prepend(box);
    if (state) el.appendChild(below);
    if (hikes) { here(); return; }
    wait(el, state || drives ? LOSTRIDE : hike ? LOST : LOSTLAND, here, fit, box);
  }

  // Does a rule of the place itself tell a closure or closed hours on Forest Service ground at this spot? Then "not known here" is said of the other orders only (js/forest-orders.js).
  function closes(el, at) {
    var p = el._props || {}, source = el._source;
    return !!source && (hikes || []).some(function (h) {
      return /National Forest|Forest Service/.test(h.by) && h.rules.some(function (r) { return r[0] === 'Closed' || r[0] === 'Night'; }) &&
        (matches(h, at, p, source) || el._search && matches(h, at, el._search, 'search'));
    });
  }

  function tripPlaces(lines, kind) {
    var foot = kind === 'foot' || kind === 'bicycle';
    return (hikes || []).filter(function (h) {
      return (h.ride ? !foot || h.foot || h.bike && kind === 'bicycle' : foot || h.road) && lines.some(function (l) { return meets(h, l); });
    });
  }

  // Only shorten an explicit date range. Keep the scope of partial and
  // conditional closures, and don't infer access from a date that has passed.
  function closureLine(text, today) {
    var dates = /from ([A-Z][a-z]+ \d{1,2})(, \d{4})? through ([A-Z][a-z]+ \d{1,2})(, \d{4})?/i.exec(text);
    if (!dates) return null;
    var year = today.getFullYear(), start = dates[1], end = dates[3];
    var first = new Date(start + (dates[2] || ', ' + year));
    var last = new Date(end + (dates[4] || ', ' + year));
    if (!dates[2] && !dates[4] && last < first) {
      if (today < first) first.setFullYear(year - 1);
      else last.setFullYear(year + 1);
    }
    last.setHours(23, 59, 59, 999);
    if (!(today >= first && today <= last)) return null;
    var who = /closed to motor vehicles/i.test(text) ? 'No motor vehicles' : 'Closure';
    return who + ' through ' + end + (dates[4] || '');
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
  function summary(p, area, today) {
    if (!hikes) return null;
    var at = { lng: p[2], lat: p[3] }, props = { name: p[0], kind: p[1], area: area };
    var found = hikes.filter(function (h) { return matches(h, at, props, 'search'); });
    if (!found.length) return null;
    var id = found[0].id, rules = [];
    function label(text) {
      var canonical = found[0].names.length === 1 ? found[0].names[0] : '';
      return { id: id, text: text, canonical: canonical === '*' ? '' : B.bare(canonical) };
    }
    found.forEach(function (h) { rules = rules.concat(h.rules); });
    var closed = rules.filter(function (r) { return r[0] === 'Closed'; });
    for (var i = 0; i < closed.length; i++) {
      var active = closureLine(closed[i][1], today);
      if (active) return label(active);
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
  B.permits = {
    summary: summary,
    closes: closes,
    lost: LOST, lostRide: LOSTRIDE, motor: motor, rides: rides, ready: function () { return !!hikes; }, load: load, show: show,
    said: function (props, lines, source) {
      return (hikes || []).filter(function (h) { return about(h, motor(source, props)) && kinds(h, source) && called(h, props, false) && lines.some(function (l) { return meets(h, l); }); }).map(sentence);
    },
    state: function (props, lines, source) { return hikes && rides(source, props) ? ruled(lines) : []; },
    alerts: function () { return (hikes || []).filter(function (h) { return h.alert; }).map(function (h) { return { id: h.id, say: h.alert, boxes: boxes(h), marks: h.marks || [], along: !!h.along }; }); },
    tripAlerts: function (lines, kind) {
      return tripPlaces(lines, kind).map(function (h) {
        if (h.alert) return h.alert;
        if (h.rules.some(function (r) { return r[0] === 'Closed'; })) return 'Closure on or near this route. See trip notes.';
        if (h.rules.some(function (r) { return /^(Permit|Pass|Timed entry|Season|Night|Hours)$/.test(r[0]); })) return 'Check permits and access limits in trip notes.';
        return '';
      }).filter(Boolean);
    },
    // A trip has no trail names to go by, only its way: every rule whose ground it touches is said. With a motor, those about riding and about
    // the road; by bicycle or on foot, those about hiking, and of the riding places those that ask it of everyone.
    trip: function (lines, kind) {
      return tripPlaces(lines, kind).map(function (h) { return 'On or close to this trip, ' + h.by + '. ' + sentence(h); })
        .concat(hikes && /^(atv|utv|motorcycle)$/.test(kind) ? ruled(lines) : []);
    }
  };
})();
