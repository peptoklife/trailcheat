/* Trailcheat: Forest Service closure orders, for the two regions that publish a list this map can read: the Intermountain Region
   (Utah, Nevada, southern Idaho, western Wyoming) and the Southwestern Region (Arizona, New Mexico).
   Drawn from our own dated copy (js/forest-orders.json, made by tools/forest_orders.py: which order is a closure, and which is only a
   camping or fire rule, is decided there). Works like js/closures.js, with its helpers: somebody who taps a spot in one of those forests, or
   plans a trip there, also gets today's list, always the whole region's and never the place, checked against the server's own count.
   Words matter here. The list does not hold every order, so nothing on it is never "open" or "no closures". A list that did not come
   is said, and so is a national forest whose orders are on no list we can read: "not known". */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map || !B.closures) return;
  var map = B.map, L = window.LEGEND, kit = B.closures.kit, row = kit.row, $ = function (id) { return document.getElementById(id); };
  var KEEP = 30 * 60000, WAIT = 15000, AGAIN = 60000;
  // Fields and shapes as in tools/forest_orders.py: change them together. box: around the forests and orders of the region.
  var ASK = '/query?outSR=4326&geometryPrecision=5&maxAllowableOffset=0.0002&outFields=forestname,unitid,ordername,ordernum,ordertype,description,temporaltype,startdate,enddate,rescinddate,hyperlink,pub_date';
  var REGIONS = {
    r4: { server: 'https://apps.fs.usda.gov/fsgisx02/rest/services/r04/R04_Alerts_And_Closures_01/MapServer/0', box: [-120.3, 35.8, -108.8, 45.8], list: 'the Forest Service’s list for its Intermountain Region' },
    r3: { server: 'https://apps.fs.usda.gov/fsgisx02/rest/services/r03/r03_ForestOrder_01/MapServer/1', box: [-113.2, 31.2, -99.4, 37.1], list: 'the Forest Service’s list for its Southwestern Region' }
  };
  var KIND = { shut: 'closed by an order', motor: 'closed to motor vehicles by an order', snow: 'closed to snow machines by an order' };
  // copy: our dated file. live, failed, asking: for each region today's orders with t, when they came; when the last try failed; the request on its way.
  var copy = null, getting = null, live = {}, failed = {}, asking = {}, on = false;

  // ---- The lists
  function ourCopy() {
    if (copy) return Promise.resolve(copy);
    if (!getting) getting = fetch('js/forest-orders.json', { cache: 'no-cache' }).then(function (r) {
      if (!r.ok) throw new Error('orders ' + r.status);
      return r.json();
    }).then(function (d) {
      if (!Array.isArray(d.rules) || !Object.keys(REGIONS).every(function (r) { return d.regions[r] && d.regions[r].orders.length && d.regions[r].zone.length; })) throw new Error('orders: not a list');
      copy = d; getting = null;
      Object.keys(REGIONS).forEach(function (r) { sort(d.regions[r].orders); });
      draw();
      return d;
    }).catch(function () { getting = null; return null; });
    return getting;
  }
  function digits(n) { return String(n || '').replace(/\D/g, '').replace(/^0+/, ''); }
  function kindOf(p) {                       // kind() in tools/forest_orders.py: change both
    var n = digits(p.ordernum), words = p.ordername + ' ' + p.description;
    for (var i = 0; i < copy.rules.length; i++) if (copy.rules[i][0] === n && words.indexOf(copy.rules[i][1]) >= 0) return copy.rules[i][2];
    if (p.ordertype === 'Motor Vehicle Use Prohibition') return 'motor';
    if (/Firearm|Fire Restriction/.test(p.ordertype)) return '';
    return /\bclos(ed|ure|ures)\b/i.test(p.ordertype + ' ' + p.ordername) ? 'shut' : '';
  }
  function sort(orders) { orders.forEach(function (f) { f.properties.kind = kindOf(f.properties); }); return orders.filter(function (f) { return f.properties.kind; }); }
  function ask(url, signal) {
    return fetch(url, { credentials: 'omit', cache: 'no-store', signal: signal }).then(function (r) {
      if (!r.ok) throw new Error('orders ' + r.status);
      return r.json();
    }).then(function (d) { if (!d || d.error) throw new Error('orders: the server sent an error'); return d; });
  }
  function fresh(r) { return !!live[r] && Date.now() - live[r].t < KEEP; }
  function today(r) {                        // always comes back; look at fresh() after it
    if (!copy || fresh(r) || Date.now() - (failed[r] || 0) < AGAIN) return Promise.resolve();
    if (asking[r]) return asking[r];
    if (navigator.onLine === false) { failed[r] = Date.now(); return Promise.resolve(); }
    var stop = new AbortController(), timer = setTimeout(function () { stop.abort(); }, WAIT);
    // Without the orders that are never drawn: they are four fifths of the size.
    var url = REGIONS[r].server + ASK + '&where=' + encodeURIComponent('ordernum IS NULL OR ordernum NOT IN (' + copy.regions[r].skip.map(function (n) { return "'" + n + "'"; }).join(',') + ')');
    asking[r] = Promise.all([ask(url + '&f=geojson', stop.signal), ask(url + '&f=json&returnCountOnly=true', stop.signal)]).then(function (a) {
      var all = a[0].features, n = a[1].count;
      // Neither list has ever been empty: an empty one is a fault at the source, and so is an order without its shape.
      if (!Array.isArray(all) || !n || all.length !== n || !all.every(function (f) { return f.geometry && f.geometry.coordinates && f.geometry.coordinates.length; })) throw new Error('orders: not the whole list');
      live[r] = { orders: sort(all), t: Date.now() }; failed[r] = 0;
      draw();
    }).catch(function () { failed[r] = Date.now(); }).then(function () { clearTimeout(timer); asking[r] = null; say(); });
    return asking[r];
  }
  window.addEventListener('online', function () { failed = {}; });
  function best(r) {                         // today's list, or the newer of an older reading and our copy
    var l = live[r];
    return l && (fresh(r) || new Date(l.t) > kit.day0(copy.date)) ? l : copy.regions[r];
  }

  // ---- Words
  function text(s) { return String(s || '').replace(/\s+/g, ' ').trim(); }
  function utc(t) { return new Date(t).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' }); }
  function iso(t) { return new Date(t).toISOString().slice(0, 10); }
  function now() { var d = new Date(); return new Date(d.getTime() - d.getTimezoneOffset() * 60000).toISOString().slice(0, 10); }
  function later(p) { return !!p.startdate && iso(p.startdate) > now() && !(p.enddate && p.startdate >= p.enddate); }
  function when(p) {
    if (!p.startdate) return 'the list gives no dates: ask the ranger district';
    if (p.enddate && p.startdate >= p.enddate) return 'the list gives one day only, ' + utc(p.startdate) + ', which cannot be right: go by the rule and the order itself';
    var far = !p.enddate || new Date(p.enddate).getUTCFullYear() > new Date().getFullYear() + 20;
    var s = 'From ' + utc(p.startdate) + (far ? ', until it is withdrawn' : ' until ' + utc(p.enddate));
    if (p.temporaltype === 'Seasonal') s += ' (an order for part of each year)';
    if (p.rescinddate && iso(p.rescinddate) < now()) return s + '. The list says it was withdrawn on ' + utc(p.rescinddate) + ', but still has it: ask the ranger district';
    if (!far && iso(p.enddate) < now()) return s + '. That date has passed, but it is still on the list: it may have been renewed';
    return s + (later(p) ? '. Not started yet' : '');
  }
  function rule(p) {
    var s = text(p.description);
    return s ? s + (s.length > 240 && !/[.!?]$/.test(s) ? '… (cut short in the list: read the order)' : '') : 'not in the list: read the order';
  }

  // ---- What lies here
  function polys(g) { return g.type === 'Polygon' ? [g.coordinates] : g.coordinates; }
  function near(r, x, y) { var b = REGIONS[r].box; return x > b[0] && x < b[2] && y > b[1] && y < b[3]; }
  function regions(where) { return Object.keys(REGIONS).filter(function (r) { return near(r, where.lng, where.lat); }); }
  function listed(r, where) { return kit.inside(copy.regions[r].zone, where.lng, where.lat); }      // in a forest that has orders on the list
  function at(r, where, reach) {
    var seen = {};
    return best(r).orders.filter(function (f) {
      var p = f.properties, key = p.ordernum + p.ordername + p.description + p.startdate;
      if (!p.kind || seen[key]) return false;
      // Narrow strips along roads: a tap beside one counts, like a tap on a line.
      var hit = polys(f.geometry).some(function (q) { return kit.inside([q], where.lng, where.lat) || q.some(function (ring) { return kit.metres(ring, where.lng, where.lat) <= reach; }); });
      if (hit) seen[key] = true;
      return hit;
    }).map(function (f) { return f.properties; });
  }
  function forest(where) {                   // on national forest land, as far as the land layer is loaded here
    return (B.held('land') || []).some(function (f) {
      return f.properties.kind === 'National forest' && f.geometry && /Polygon/.test(f.geometry.type) && kit.inside(polys(f.geometry), where.lng, where.lat);
    });
  }

  // ---- Every popup on a national forest, with the layer on or off. The box is there at once and fills in.
  function source(r) { return best(r) === live[r] ? REGIONS[r].list + ', read ' + kit.time(live[r].t) : 'our copy of ' + REGIONS[r].list + ', from ' + kit.day(kit.day0(copy.date)); }
  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  function fill(box, where, reach, waiting, idaho) {
    var mine = regions(where);
    box.textContent = '';
    box.className = 'shut-box';
    box.hidden = false;
    if (!copy && mine.length) {
      box.hidden = !forest(where);
      row(box, 'Forest Service closures', waiting ? 'looking…' : 'the list did not load, so not known here. Ask the ranger district.');
      return;
    }
    var found = [], also = [], used = [];
    mine.forEach(function (r) {
      at(r, where, reach).forEach(function (p) {
        if (used.indexOf(r) < 0) used.push(r);
        (idaho[digits(p.ordernum)] ? also : found).push(p);
      });
    });
    var home = mine.filter(function (r) { return listed(r, where); })[0];
    if (!found.length && !also.length) {
      if (home) {
        if (fresh(home)) row(box, 'Forest Service closures', 'none listed at this spot. ' + cap(source(home)) + '. It does not hold every order, and camping, fire and other rules are left out here: check with the ranger district.');
        else if (waiting) row(box, 'Forest Service closures', 'asking for today’s list…');
        else row(box, 'Forest Service closures', 'not known. Today’s list could not be read. ' + cap(source(home)) + ', has none at this spot, but newer ones may exist: check with the ranger district.');
      } else if (forest(where)) row(box, 'Forest Service closures', 'not known here. This map has no list of this forest’s closure orders: look at the forest’s own page for alerts, or ask the ranger district.');
      else box.hidden = true;
      return;
    }
    if (found.length) {
      box.className = 'shut-box shut-here';
      var h = document.createElement('h4'), soon = found.every(later), kinds = found.map(function (p) { return p.kind; });
      h.textContent = found.length > 1 ? found.length + ' Forest Service closure orders here' : (soon ? 'Later: ' : '') + { shut: 'Forest Service closure', motor: 'No motor vehicles', snow: 'No snow machines' }[kinds[0]] + (soon ? '' : ' here');
      box.appendChild(h);
    }
    var above = box.previousElementSibling;       // a closure comes before "none listed" on the other list
    if (found.length && above && above.classList.contains('shut-box') && !above.classList.contains('shut-here')) above.parentNode.insertBefore(box, above);
    found.forEach(function (p) {
      var one = document.createElement('div'), url = kit.safe(p.hyperlink);
      row(one, text(p.ordername) || 'Order without a name', KIND[p.kind]);
      row(one, 'When', when(p));
      row(one, 'Rule', rule(p));
      row(one, 'Order', [text(p.ordernum), text(p.forestname)].filter(Boolean).join(', '));
      if (url) {
        var a = document.createElement('a');
        a.href = url; a.textContent = /\/alerts\/?$/.test(url) ? 'The forest’s alerts and orders' : 'The order or notice'; a.target = '_blank'; a.rel = 'noopener noreferrer'; a.className = 'site-link';
        one.appendChild(a);
      }
      box.appendChild(one);
    });
    // The same order on Idaho Parks' list is in the box above; the dates of the two lists can differ, so ours are said.
    also.forEach(function (p) { row(box, 'Also on the Forest Service’s list', text(p.ordername) + ' (' + text(p.ordernum) + '). ' + when(p) + '.'); });
    row(box, 'Source', cap(used.map(source).join('; ')) + '.' + (waiting ? ' Asking for today’s list…' : used.every(fresh) ? '' : ' Today’s list could not be read, so newer orders may be missing.') +
      ' It is not a legal document and does not hold every order: the signed order and the signs decide.');
  }
  function box(where) {
    if (!regions(where).length && !forest(where)) return null;
    var el = document.createElement('div'), reach = kit.finger(where), idaho = {};
    fill(el, where, reach, true, idaho);
    if (!regions(where).length) return el;
    ourCopy().then(function () {
      if (!copy) { fill(el, where, reach, false, idaho); return; }
      fill(el, where, reach, true, idaho);
      // Today's list only where it can matter: in a forest that is on it, or where our copy has something.
      var want = regions(where).filter(function (r) { return listed(r, where) || at(r, where, reach).length; });
      return Promise.all([B.closures.here(where)].concat(want.map(today))).then(function (a) { idaho = a[0]; fill(el, where, reach, false, idaho); });
    });
    return el;
  }

  // ---- A planned trip (js/plan.js): line, [[lng, lat], ...]; idaho: what B.closures.along said. Promise of null (no such forest on the way) or
  // { names, also, fresh, date }; also: orders the Idaho list has named already. Snow machine orders are left out: the planner has no such machine.
  function along(line, idaho) {
    var pts = kit.steps(line), mine = Object.keys(REGIONS).filter(function (r) { return pts.some(function (p) { return near(r, p[0], p[1]); }); });
    if (!mine.length) return Promise.resolve(null);
    return ourCopy().then(function () {
      if (!copy) return { names: [], unknown: true };
      var known = (idaho && idaho.orders) || {};
      function hits(r) {
        return best(r).orders.filter(function (f) {
          if (!f.properties.kind || f.properties.kind === 'snow') return false;
          return polys(f.geometry).some(function (q) {
            var w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
            q[0].forEach(function (p) { w = Math.min(w, p[0]); e = Math.max(e, p[0]); s = Math.min(s, p[1]); n = Math.max(n, p[1]); });
            // Touching or crossing a closed strip counts too, as in js/closures.js: better one warning too many.
            return pts.some(function (p) {
              return p[0] > w - 0.0003 && p[0] < e + 0.0003 && p[1] > s - 0.0003 && p[1] < n + 0.0003 &&
                (kit.inside([q], p[0], p[1]) || q.some(function (ring) { return kit.metres(ring, p[0], p[1]) <= 20; }));
            });
          });
        });
      }
      mine = mine.filter(function (r) { return pts.some(function (p) { return near(r, p[0], p[1]) && kit.inside(copy.regions[r].zone, p[0], p[1]); }) || hits(r).length; });
      if (!mine.length) return null;
      return Promise.all(mine.map(today)).then(function () {
        var names = {}, also = {};
        mine.forEach(function (r) {
          hits(r).forEach(function (f) { var p = f.properties; (known[digits(p.ordernum)] ? also : names)[text(p.ordername) + ' (' + KIND[p.kind] + (later(p) ? ', from ' + utc(p.startdate) : '') + ')'] = true; });
        });
        return { names: Object.keys(names), also: Object.keys(also).length, fresh: mine.every(fresh), date: mine.map(source).join('; ') };
      });
    });
  }

  // ---- Drawing. 'shut-anchor' (js/map.js) keeps the place in the drawing order; the layer's switch is the one of js/closures.js.
  function shapes() {
    var idaho = B.closures.drawn(), out = [];
    Object.keys(REGIONS).forEach(function (r) {
      best(r).orders.forEach(function (f) {
        var p = f.properties;
        if (!p.kind) return;
        // The same order, drawn from Idaho Parks' list already: left out here, unless ours reaches farther than theirs.
        var i = idaho[digits(p.ordernum)];
        if (i && polys(f.geometry).every(function (q) { return q[0].every(function (c) { return c[0] > i[0] - 0.003 && c[0] < i[2] + 0.003 && c[1] > i[1] - 0.003 && c[1] < i[3] + 0.003; }); })) return;
        out.push({ type: 'Feature', geometry: f.geometry, properties: { kind: p.kind, later: later(p), label: text(p.ordername) + (later(p) ? ' (from ' + utc(p.startdate) + ')' : '') } });
      });
    });
    return { type: 'FeatureCollection', features: out };
  }
  function draw() {
    say();
    if (!on || !copy || !map.getLayer('shut-anchor')) return;
    if (map.getSource('forest_orders')) { map.getSource('forest_orders').setData(shapes()); return; }
    var mine = B.drawn.closures, snow = ['==', ['get', 'kind'], 'snow'], shut = ['==', ['get', 'kind'], 'shut'], soon = ['get', 'later'];
    var color = ['case', shut, L.orderShut.color, L.orderMotor.color], W = ['interpolate', ['linear'], ['zoom'], 7, 1, 12, 2.2, 16, 3];
    map.addSource('forest_orders', { type: 'geojson', data: shapes(), attribution: 'Closure orders: <a href="/sources#forest-orders" target="_blank">USDA Forest Service, Intermountain and Southwestern Regions</a>' });
    [{ id: 'order-fill', type: 'fill', source: 'forest_orders', paint: { 'fill-color': color, 'fill-opacity': ['case', ['any', snow, soon], 0, shut, 0.2, 0.12] } },
      { id: 'order-edge', type: 'line', source: 'forest_orders', filter: ['!', snow], layout: { 'line-join': 'round' }, paint: { 'line-color': color, 'line-width': W, 'line-opacity': ['case', soon, 0.45, 1] } },
      { id: 'order-snow', type: 'line', source: 'forest_orders', filter: snow, layout: { 'line-join': 'round' }, paint: { 'line-color': L.orderSnow.color, 'line-width': W, 'line-dasharray': [4, 2.5], 'line-opacity': ['case', soon, 0.45, 1] } },
      { id: 'order-name', type: 'symbol', source: 'forest_orders', minzoom: 11, layout: { 'text-field': ['get', 'label'], 'text-font': B.font, 'text-size': 11.5, 'text-max-width': 9 },
        paint: { 'text-color': color, 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.7 } }].forEach(function (l) { map.addLayer(l, map.getLayer('shut-fill') ? 'shut-fill' : 'shut-anchor'); mine.splice(mine.length - 1, 0, l.id); });
    if (B.layers) B.layers.apply();
  }
  var words = document.createElement('p');
  words.className = 'layer-note';
  words.setAttribute('role', 'status');
  $('sec-closures').insertBefore(words, $('failed-closures').nextSibling);
  function shows() {
    var v = B.flatBounds();
    return Object.keys(REGIONS).filter(function (r) { var b = REGIONS[r].box; return v.getWest() < b[2] && v.getEast() > b[0] && v.getSouth() < b[3] && v.getNorth() > b[1]; });
  }
  function say() {
    var mine = shows();
    words.hidden = !on || !mine.length;
    words.textContent = !copy ? (getting ? 'Getting the Forest Service’s orders…' : 'The Forest Service’s orders did not load. None are drawn: that does not mean there are none.')
      : 'Forest Service orders: ' + mine.map(source).join('; ') + '. Tap a spot in a national forest to read today’s list. Paler: not started yet.';
  }
  function look() {
    if (!on || !shows().length || copy) { say(); return; }
    ourCopy().then(say);
    say();
  }
  map.on('moveend', look);
  B.orders = { turn: function (want) { on = want; if (on) draw(); look(); }, draw: draw, box: box, along: along };
  if (B.groups.filter(function (x) { return x.id === 'closures'; })[0].on && map.getLayer('shut-anchor')) B.orders.turn(true);
})();
