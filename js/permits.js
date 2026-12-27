/* Trailcheat: hikes that need a permit, a timed entry or a look at the season first. layers/permits.json holds the rules, each read on its
   official page on the day it names; tools/check_permits.py tests it. Asked for only when a trail is tapped, saved or planned, or when
   Search is used. The rule is said in the popup, in the GPX and KML files, and under a planned trip.

     B.permits.load()              a promise of the list; it fails when the list did not come, and the next call asks again
     B.permits.show(el, at, props, source, fit)   puts the rules for what was tapped into a popup, now or as soon as they are here
     B.permits.said(props, line)   the sentences for a trail that runs along line, for a file
     B.permits.trip(lines, foot)   the sentences for a trip

   What must stay: never "you may go", never "no permit needed". A trail that is not in the list has no words from here; a list that did
   not load says so. Links go only to the hosts named here, whatever the file says. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B) return;
  var HOSTS = ['www.nps.gov', 'www.blm.gov', 'www.recreation.gov', 'www.parks.ca.gov', 'coloradosprings.gov', 'dec.ny.gov', 'www.phoenix.gov', 'www.nhstateparks.org',
    'www.visitmaroonbells.com', 'visitglenwood.com', 'havasupaireservations.com', 'gomuirwoods.com', 'sedonashuttle.com', 'www.sgwa.org', 'www.mountwashingtonavalanchecenter.org'];
  var LOST = 'The list of hikes with permits, timed entry and closures did not load. This hike may need a permit or be closed: check with the land manager.';
  var hikes = null, asked = null, NEAR = 0.0015;      // a tap may be a little off the line

  function sound(h) {
    function words(x) { return typeof x === 'string' && !!x; }
    function number(x) { return typeof x === 'number' && isFinite(x); }
    return !!h && Array.isArray(h.names) && h.names.length > 0 && h.names.every(words) && Array.isArray(h.box) && h.box.length === 4 && h.box.every(number) && h.box[0] < h.box[2] && h.box[1] < h.box[3] &&
      Array.isArray(h.rules) && h.rules.length > 0 && h.rules.every(function (r) { return Array.isArray(r) && words(r[0]) && words(r[1]); }) &&
      words(h.by) && words(h.area) && /^\d{4}-\d\d-\d\d$/.test(h.read) && [h.not, h.long].every(function (l) { return !l || Array.isArray(l) && l.every(words); }) && (!h.more || Array.isArray(h.more) && h.more.every(function (l) { return Array.isArray(l) && words(l[0]) && words(l[1]); })) &&
      (!h.aka || Array.isArray(h.aka) && h.aka.every(function (a) { return Array.isArray(a) && words(a[0]) && number(a[1]) && number(a[2]); }));
  }
  function load() {
    if (hikes) return Promise.resolve(hikes);
    if (asked) return asked;
    var stop = new AbortController(), late = setTimeout(function () { stop.abort(); }, 15000);
    asked = fetch('layers/permits.json', { cache: 'no-cache', signal: stop.signal }).then(function (r) {
      if (!r.ok || r.headers.get('X-No-Signal')) throw new Error('permits');
      return r.json();
    }).then(function (d) {
      if (!d || d.v !== 1 || !Array.isArray(d.hikes) || !d.hikes.length || !d.hikes.every(sound)) throw new Error('permits');
      hikes = d.hikes;
      document.dispatchEvent(new Event('bcm:permits'));
      return hikes;
    });
    asked.then(function () { clearTimeout(late); }, function () { clearTimeout(late); asked = null; });
    return asked;
  }

  // ---- Which rules are meant
  function inBox(b, at, d) { return at[0] >= b[0] - d && at[0] <= b[2] + d && at[1] >= b[1] - d && at[1] <= b[3] + d; }
  function called(h, p, search) {
    var mine = [p.name, p.part, p.also].filter(Boolean).map(B.bare);
    function starts(n) { n = B.bare(n); return mine.some(function (m) { return m === n || m.indexOf(n + ' ') === 0; }); }
    if ((h.not || []).some(starts)) return false;
    return h.names.concat(search ? (h.aka || []).map(function (a) { return a[0]; }) : []).some(function (n) {
      if (n === '*') return !search && (!h.wild || !!p.wilderness);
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
  function date(h) { var d = h.read.split('-'); return new Date(+d[0], +d[1] - 1, +d[2]); }
  function day(h) { return date(h).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }); }
  function age(h) {
    return 'Read on the official page on ' + day(h) + '.' + (Date.now() - date(h) > 120 * 864e5 ? ' That is more than four months ago, so it may be out of date.' : '') + ' Rules change: check the official page before you go.';
  }
  function link(url) {
    var m = /^https:\/\/([a-z0-9.-]+)\//.exec(url || '');
    return m && HOSTS.indexOf(m[1]) >= 0 ? url : '';
  }
  function sentence(h) { return h.rules.map(function (r) { return r[0] + ': ' + r[1]; }).join(' ') + ' ' + age(h) + (link(h.link) ? ' ' + h.link : ''); }

  // ---- The popup
  function line(box, k, v) {
    var p = document.createElement('p'), b = document.createElement('strong');
    b.textContent = k + ': ';
    p.append(b, v);
    box.appendChild(p);
  }
  function fill(box, found) {
    box.textContent = '';
    box.className = 'permit';
    found.forEach(function (h) {
      h.rules.forEach(function (r) { line(box, r[0], r[1]); });
      var small = document.createElement('p');
      small.className = 'permit-read';
      small.textContent = age(h);
      box.appendChild(small);
      [['Official page: ' + h.by, h.link]].concat(h.more || []).forEach(function (l) {
        if (!link(l[1])) return;
        var a = document.createElement('a');
        a.href = l[1]; a.textContent = l[0]; a.rel = 'noopener noreferrer'; a.target = '_blank'; a.className = 'site-link';
        box.appendChild(a);
      });
    });
  }
  // source: the layer tapped, or 'search' for a pin that Search set (props.kind: what Search calls it; props.box: the ground of a long trail)
  function show(el, at, props, source, fit) {
    var p = props || {}, search = source === 'search';
    if (source === 'trails' ? p.motor || p.vehicle : source !== 'sites' && source !== 'land' && !search) return;
    var hike = source === 'trails' || (search ? !/^(Town or place|Road or street|Airport|Motor trail|4x4|ATV|Motorcycle)/.test(p.kind || '') : p.icon === 'siteTrailhead');
    var box = document.createElement('div'), title = el.querySelector('h3');
    box.setAttribute('role', 'status');
    // A long trail that Search knows only by one point: named in the rule itself, in its own square
    function far(h) { return search && !p.box && h.area === p.area && (h.long || []).some(function (n) { return B.bare(n) === B.bare(p.name || ''); }); }
    function here() {
      var found = hikes.filter(function (h) {
        if (far(h)) return true;
        if (p.box && search ? p.box[0] > h.box[2] || p.box[2] < h.box[0] || p.box[1] > h.box[3] || p.box[3] < h.box[1] : !inBox(h.box, [at.lng, at.lat], NEAR)) return false;
        return source === 'land' ? !!h.land && h.land === p.name : called(h, p, search);
      });
      if (found.length) fill(box, found); else box.remove();
    }
    if (title && title.parentNode === el) title.after(box); else el.prepend(box);
    if (hikes) { here(); return; }
    if (hike) { box.className = 'permit'; line(box, 'Permit', 'Looking for permit and closure rules\u2026'); }
    load().then(here, function () {
      if (!hike) { box.remove(); return; }
      box.textContent = '';
      line(box, 'Permit', LOST);
    }).then(function () { if (fit && el.isConnected) fit(); });
  }

  B.permits = {
    lost: LOST, ready: function () { return !!hikes; }, load: load, show: show,
    said: function (props, lines) {
      return (hikes || []).filter(function (h) { return called(h, props, false) && lines.some(function (l) { return touches(h.box, l); }); }).map(sentence);
    },
    // A trip has no trail names to go by, only its way: every rule whose ground it touches is said. In a car, those about the road.
    trip: function (lines, foot) {
      return (hikes || []).filter(function (h) { return (foot || h.road) && lines.some(function (l) { return touches(h.box, l); }); })
        .map(function (h) { return 'On or close to this trip, ' + h.by + '. ' + sentence(h); });
    }
  };
})();
