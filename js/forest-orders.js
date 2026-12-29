/* Trailcheat: Forest Service closure orders, for the regions in REGIONS below: the Intermountain Region (Utah, Nevada, southern Idaho,
   western Wyoming). The Southwestern Region and the Pacific Northwest Region (Oregon, Washington) are ready in tools/forest_orders.py but switched
   off there (SHOW) until the owner decides. "old" in REGIONS: a list in the Pacific Northwest's shape (north() below), and its orders a person found gone or replaced.
   The copy is big, so it loads only where one of its orders can be on the screen, or for a tap or a trip in a forest that has a list: "cells"
   below says where that is.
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
  // Fields and shapes as in tools/forest_orders.py: change them together.
  var ASK = '/query?outSR=4326&geometryPrecision=5&maxAllowableOffset=0.0002&outFields=forestname,unitid,ordername,ordernum,ordertype,description,temporaltype,startdate,enddate,rescinddate,hyperlink,pub_date';
  var CELL = 0.125, COPIED = '2026-12-26';                           // cells: squares of so many degrees from corner (counted in squares), rows from south to north
  var REGIONS = {      // written by tools/forest_orders.py
    r4: { server: 'https://apps.fs.usda.gov/fsgisx02/rest/services/r04/R04_Alerts_And_Closures_01/MapServer/0', list: 'the Forest Service’s list for its Intermountain Region', name: 'Intermountain Region', legal: false, corner: [-962, 287],
      cells: '0000000000000000000000000000000000000110000000000000000000000000000000000000000000000000000 0000000000000000000000000000000000001110000000000000000000000000000000000000000000000000000 0000000000000000000000000000000000011100000000000000000000000000000000000000000000000000000 0000000000000000000000000000000000112100000000000000000000000000000000000000000000000000000 0000000000000000000000000000000001111100000000000000000000000000000000000000000000000000000 0000000000000000000000000000000001100000000000000000000000000000000000000000000000000000000 0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000 0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000 0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000 0000000000000000000000000000000000000000000000000000000000000000000000000000000000000000000 0000000000000000000000000000000000000000000000000000011000000000000000000000000000000000000 0000000000000000000000000000000000000000000000000001112100000000000000000000000000000000000 0000000000000000000000000000000000000000000000000011112100011111100000000000000000000000000 0000000000000000000000000000000000000000000000000111112200111111100110000000000000111000000 0000000000000000000000000000000000000000000000000111010001111111111110000000000000111110000 0000000000000000000000000000000000000000000000000000000000011111111111000000000001111111000 0000000000000000000000000000000000011000000000000000000000001111111111111000000000111111000 0000001110001110000000001011100000011100000000000000000000000001111111221000000000000000000 0000111110111110000000000011100000011110000000000000000000000121111112211000000000000000000 0000111111111110000000000011100000000110000000000000000000001121111001110000000000000001110 0001111111111100000000001111100000000110000000000000000000000122111111210000000000000001111 0011111111100000000001111111111110000000000000000000000000000122111112200000000000000101110 0022111111100000000011111111111110000000000000000000000000000122211112200000000000000001110 0021111111000000001111111111111110000111100000000000000000000122220111110000000000000000000 0011100000000000001111111011111110000111100000000000000000000002221122111000000000000000000 0011000000000000000111111111111100000111111111000000000000000000110022111000000000000000000 0011000000000000000001111111111100000111111111011100000000000001210011111000000000000000000 0111000000000000000000111111111100000111000111011100000000000002200001111100000000000000000 0111100000000000000000001110011100000000000011000000000000000001101111111100000000000000000 0111100000000000000000000110000000000000000011000000000000000000100110011101000000000000000 2210000000000000000000000000000000000000000011000000000000000000000110111100000000000000000 0000000000000000000000000000000000000000000011000000000000000000000121111000000000000000000 0000000000000000000000000000000000000000000000000000000000001111000122111110000000000000000 0000000000000000000000000000000000001100000000000000000000001111000011111110000000000000000 0000000000000000000000000000000000001110000000000000000000000000000011111100000000000000000 0000000000000000000000000000000000001110000000000000000000001100000011111110000000000000000 0000000000000000000000000000000000000111000000000000000000001100000122112220000000000000000 0000000000000000000000000000000000000111000000000000000000001101001222002211000000000000000 0000000000000000000000000000000000000111110000000000000000000000000121012111100000000000000 0000000000000000000000000000000000000011110000000000000000000000001220001122211111000000000 0000000000000000000000000000000000000000110000000000000000000000001210000111111211000000000 0000000000000000000000000000000000000000111000000000000000000000001100000000011100000000000 0000000000000000000000000000000000000000000000000000000000000000002211111000000000000000000 0000000000000000000000000000000001100000000000000000000000000000011222111000000100000000000 0000000000000000000111000000000001100000000000000000000000000000011111110000000000000000000 0000000000000000000111100000000001110011000000000000000000000000011111110000000000000000000 0000000000000000000011110000000011111111100000000000000000000000011121111000000000000000000 0000000000000000000001110000000011111111110000000000111000000000010222200000010000000000000 0000000000000000000001110000000000111111111000011100111111000000110122200000000000000000000 0000000000000000000000000000000000000000000000111111100011011100110011100000000000000000000 0000000000000000000000000000000000000000000000111111110011011100110011100001210000000000000 0000000000000000000000000000000000000000000000111110110101111111110011111001211000000000000 0000000000000000000000000000000000000000000000000000100001100011100011111121111000000000011 0000000000000000000000000000000000000000000000000000000000100001000011111121111001000001111 0000000000000000000000000000000000000000000000000000000000000111110011111121111000000011110 0000000000000000000000000000000000000000000000000000000000000111110000111121211000011111100 0000000000000000000000000000000000000000000000000000000000000000110000111112211100121111000 0000000000000000000000000000000000000000000000000000000000000000000000111111211100111100000 0000000000000000000000000000000000000011000000000000000000000000000000111221122211111100000 0000000000000000000000000000000000001111110100000000000000000000000002222212222222111000000 0000000000000000000000000000000000111111111111100000000000000000000002222122222222110000000 0000000000000000000000000000000001111121111111111111110000000000001002222222222222100000000 0000000000000000000000000000000012211221111111111111100111000000000022222222022221000000000 0000000000000000000000000000000011222211211111111111110111000000000000220222022222220000000 0000000000000000000000000000000001111221111111111111111111200000000010002222022222220000000 0000000000000000000000000000000011111111111111111101111112222000000000112222222222222000000 0000000000000000000000000000000111111111111111110011110122222000100002221221222222222000000 0000000000000000000000000000000211111111111111110111111222222022120012211100000002220000000 0000000000000000000000000220000221111111111111110111111122212222222112221100000000000000000 0000000000000000000000000222000221111111111111211101111111001001111111221000000000000000000 0000000000000000000000000222222221222111111111111011111111000000000001110000000000000000000 0000000000000000000000000002222220222222211111111111111110000000000000100000000000000000000 0000000000000000000000000002222222222222222111111111111000000000000000000000000000000000000 0000000000000000000000000002222222222222222221111111111000000000000000000000000000000000000 0000000000000000000000000000222222222222222211111110110000000000000000000000000000000000000 0000000000000000000000000000222222222222222211111111100000000000000000000000000000000000000 0000000000000000000000000000000002222222222211111111100000000000000000000000000000000000000 0000000000000000000000000000000000000002220111101111000000000000000000000000000000000000000 0000000000000000000000000000000000000000000000000110000000000000000000000000000000000000000'.split(' ') }
  };
  var FAR = 7;                               // farther out an order is less than a dot: nothing is drawn, and the copy is not loaded
  var KIND = { shut: 'closed by an order', motor: 'closed to motor vehicles by an order', snow: 'closed to snow machines by an order' };
  // copy: our dated file. live, failed, asking: for each region today's orders with t, when they came; when the last try failed; the request on its way.
  var copy = null, getting = null, live = {}, failed = {}, asking = {}, on = false, painted = '';

  // ---- The lists
  function ourCopy() {
    if (copy) return Promise.resolve(copy);
    if (!getting) getting = B.readJSON('js/forest-orders.json').then(function (d) {
      if (!Array.isArray(d.rules) || !Object.keys(REGIONS).every(function (r) { return d.regions[r] && Array.isArray(d.regions[r].orders) && (d.regions[r].orders.length || REGIONS[r].old) && d.regions[r].zone.length; })) throw new Error('orders: not a list');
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
    if (!p.unseen) for (var i = 0; i < copy.rules.length; i++) if (copy.rules[i][0] === n && words.indexOf(copy.rules[i][1]) >= 0) return copy.rules[i][2];
    if (p.ordertype === 'Motor Vehicle Use Prohibition') return 'motor';
    if (/Firearm|Fire Restriction/.test(p.ordertype)) return '';
    if (p.unseen && /clos(ed|ure|ing)|vehicle|enter|entry|travel/i.test(p.description)) return 'shut';      // new or changed, and nobody has read it yet: in doubt it is shown
    return /\bclos(ed|ure|ures)\b/i.test(p.ordertype + ' ' + p.ordername) ? 'shut' : '';
  }
  function sort(orders) { orders.forEach(function (f) { f.properties.kind = kindOf(f.properties); }); return orders.filter(function (f) { return f.properties.kind; }); }
  function ask(url, signal) {
    return fetch(url, { credentials: 'omit', cache: 'no-store', signal: signal }).then(function (r) {
      if (!r.ok) throw new Error('orders ' + r.status);
      return r.json();
    }).then(function (d) { if (!d || d.error) throw new Error('orders: the server sent an error'); return d; });
  }
  // The Pacific Northwest's list as the others', by the same rules as north() in tools/forest_orders.py (change both): only orders marked active, one shape
  // of areas and one of lines for each order and its dates. None at all is possible there, in spring.
  function north(r, signal) {
    var old = REGIONS[r].old, q = '&where=' + encodeURIComponent("ClosureStatus='Active'"), day = function (s) { return s === null || typeof s === 'number'; };
    var urls = [REGIONS[r].server, REGIONS[r].server.replace(/2$/, '1')];
    return Promise.all([].concat.apply([], urls.map(function (u) {
      return [ask(u + '/query?outSR=4326&geometryPrecision=5&maxAllowableOffset=0.0002&outFields=ForestUnit,FireName,ClosureOrderName,ClosureOrderNumber,ClosureDescription,ClosureStartDate,ClosureEndDate,ClosureURLlink&f=geojson' + q, signal),
        ask(u + '/query?returnCountOnly=true&f=json' + q, signal)];
    }))).then(function (a) {
      var out = {};
      [a[0], a[2]].forEach(function (d, i) {
        if (!Array.isArray(d.features) || d.features.length !== a[2 * i + 1].count || d.exceededTransferLimit || (d.properties || {}).exceededTransferLimit) throw new Error('orders: not the whole list');
        d.features.forEach(function (f) {
          var o = f.properties, g = f.geometry, num = text(o.ClosureOrderNumber), now = old[digits(num)], say = text(o.ClosureDescription);
          if (!day(o.ClosureStartDate) || !day(o.ClosureEndDate)) throw new Error('orders: other dates');
          if (now === 0 || (now ? now[4] : o.ClosureEndDate || Date.now()) < Date.now() - 2 * 864e5) return;      // gone, or ended: orders() below is exact about the last day
          if (!g || !g.coordinates || !g.coordinates.length) throw new Error('orders: an order without a shape');
          var p = now ? { ordernum: now[0], ordername: now[1], description: now[2], startdate: now[3], enddate: now[4], hyperlink: now[5] }
            : { ordernum: num, ordername: text(o.ClosureOrderName) || text(o.FireName), description: say.length > 60 ? say : '', startdate: o.ClosureStartDate, enddate: o.ClosureEndDate, hyperlink: (o.ClosureURLlink || '').split('?')[0] };
          p.forestname = text(o.ForestUnit); p.unitid = '06'; p.ordertype = 'Closure'; p.temporaltype = '';
          var key = [i, p.ordernum, p.ordername, p.startdate, p.enddate].join('|'), one = out[key] = out[key] || { type: 'Feature', properties: p, geometry: { type: i ? 'MultiLineString' : 'MultiPolygon', coordinates: [] } };
          one.geometry.coordinates = one.geometry.coordinates.concat(/^Multi/.test(g.type) ? g.coordinates : [g.coordinates]);
        });
      });
      return Object.keys(out).map(function (k) { return out[k]; });
    });
  }
  function fresh(r) { return !!live[r] && Date.now() - live[r].t < KEEP; }
  function today(r) {                        // always comes back; look at fresh() after it
    if (!copy || fresh(r) || Date.now() - (failed[r] || 0) < AGAIN) return Promise.resolve();
    if (asking[r]) return asking[r];
    if (navigator.onLine === false) { failed[r] = Date.now(); return Promise.resolve(); }
    var stop = new AbortController(), timer = setTimeout(function () { stop.abort(); }, WAIT);
    function came(list) { live[r] = { orders: sort(list), t: Date.now() }; failed[r] = 0; draw(); }
    function end() { clearTimeout(timer); asking[r] = null; say(); }
    if (REGIONS[r].old) return asking[r] = north(r, stop.signal).then(came).catch(function () { failed[r] = Date.now(); }).then(end);
    // Without the orders that are never drawn: they are four fifths of the size.
    var url = REGIONS[r].server + ASK + '&where=' + encodeURIComponent('ordernum IS NULL OR ordernum NOT IN (' + Object.keys(copy.regions[r].skip).map(function (n) { return "'" + n + "'"; }).join(',') + ')');
    // But a new order can come under one of their numbers: their names are read too, and one nobody has sorted yet is asked for in full.
    var skip = copy.regions[r].skip, q = function (a) { return a.map(function (n) { return "'" + String(n).replace(/'/g, "''") + "'"; }).join(','); };
    var names = REGIONS[r].server + '/query?returnGeometry=false&f=json&outFields=ordernum,ordername,ordertype,description&where=' + encodeURIComponent('ordernum IN (' + q(Object.keys(skip)) + ')');
    // Name, type and rule as one number, as stamp() in tools/forest_orders.py: a rule that was changed counts as new.
    function mark(p) {
      var h = 5381, s = (p.ordername || '') + '|' + (p.ordertype || '') + '|' + (p.description || '');
      for (var i = 0; i < s.length; i++) h = (h * 33 + s.charCodeAt(i)) % 4294967296;
      return h;
    }
    function unseen(p) { return !!skip[p.ordernum] && skip[p.ordernum].indexOf(mark(p)) < 0; }
    asking[r] = Promise.all([ask(url + '&f=geojson', stop.signal), ask(url + '&f=json&returnCountOnly=true', stop.signal), ask(names, stop.signal).then(function (d) {
      if (!Array.isArray(d.features) || d.exceededTransferLimit) throw new Error('orders: not all the names');
      var odd = {}, many = d.features.filter(function (f) { return unseen(f.attributes); }).length;
      d.features.forEach(function (f) { if (unseen(f.attributes)) odd[f.attributes.ordernum] = true; });
      odd = Object.keys(odd);
      return !odd.length ? [] : ask(REGIONS[r].server + ASK + '&f=geojson&where=' + encodeURIComponent('ordernum IN (' + q(odd) + ')'), stop.signal).then(function (d) {
        var own = d.features.filter(function (f) { return unseen(f.properties); });
        if (own.length !== many) throw new Error('orders: the new ones did not all come');
        own.forEach(function (f) { f.properties.unseen = true; });
        return own;
      });
    })]).then(function (a) {
      var all = a[0].features, n = a[1].count, more = a[2];
      // Neither list has ever been empty: an empty one is a fault at the source, and so is an order without its shape.
      if (!Array.isArray(all) || !n || all.length !== n || !all.concat(more).every(function (f) { return f.geometry && f.geometry.coordinates && f.geometry.coordinates.length; })) throw new Error('orders: not the whole list');
      came(all.concat(more));
    }).catch(function () { failed[r] = Date.now(); }).then(end);
    return asking[r];
  }
  window.addEventListener('online', function () { failed = {}; });
  function best(r) {                         // today's list, or the newer of an older reading and our copy
    var l = live[r];
    return l && (fresh(r) || new Date(l.t) > kit.day0(copy.date)) ? l : copy.regions[r];
  }

  // Its orders. The Pacific Northwest leaves ended ones on the list for months: those are over, also in our copy as it grows old.
  function orders(r) {
    var l = best(r).orders;
    return !REGIONS[r].old ? l : l.filter(function (f) { var p = f.properties; return !p.enddate || iso(p.enddate) >= kit.today(zones(p)[1]); });
  }

  // ---- Words
  function text(s) { return String(s || '').replace(/\s+/g, ' ').trim(); }
  function utc(t) { return new Date(t).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric', timeZone: 'UTC' }); }
  function iso(t) { return new Date(t).toISOString().slice(0, 10); }
  // The time zone of the forest, never the visitor's clock: [the one its days start in, the one they end in]. Humboldt-Toiyabe (Nevada, California) goes by
  // Pacific time, the others of the Intermountain Region by Mountain time. A forest not named here gets both, so in doubt it is closed. The last day counts whole.
  var zones = VEHICLES.zones;
  function later(p) { return !!p.startdate && iso(p.startdate) > kit.today(zones(p)[0]) && !(p.enddate && p.startdate >= p.enddate); }
  function when(p) {
    if (!p.startdate && p.enddate && p.unitid === '06') return 'Until ' + utc(p.enddate) + '. The list gives no first day';
    if (!p.startdate) return 'the list gives no dates: ask the ranger district';
    if (p.enddate && p.startdate >= p.enddate) return 'the list gives one day only, ' + utc(p.startdate) + ', which cannot be right: go by the rule and the order itself';
    var far = !p.enddate || new Date(p.enddate).getUTCFullYear() > new Date().getFullYear() + 20;
    var s = 'From ' + utc(p.startdate) + (far ? ', until it is withdrawn' : ' until ' + utc(p.enddate));
    if (p.temporaltype === 'Seasonal') s += ' (an order for part of each year)';
    if (p.rescinddate && iso(p.rescinddate) < kit.today(zones(p)[1])) return s + '. The list says it was withdrawn on ' + utc(p.rescinddate) + ', but still has it: ask the ranger district';
    if (!far && iso(p.enddate) < kit.today(zones(p)[1])) return s + '. That date has passed, but it is still on the list: it may have been renewed';
    return s + (later(p) ? '. Not started yet' : '');
  }
  function rule(p) {
    var s = text(p.description);
    return s ? s + (s.length > 240 && !/[.!?]$/.test(s) ? '… (cut short in the list: read the order)' : '') : 'not in the list: read the order';
  }

  // ---- What lies here
  function polys(g) {                        // a closed road or trail: there and back, a ring with nothing inside, so a tap or a trip beside it counts
    if (/Line/.test(g.type)) return (g.type === 'LineString' ? [g.coordinates] : g.coordinates).map(function (l) { return [l.concat(l.slice().reverse())]; });
    return g.type === 'Polygon' ? [g.coordinates] : g.coordinates;
  }
  // How much of the list can lie in this box: 2 an order, 1 only a forest that has a list, 0 nothing.
  function level(r, w, s, e, n) {
    var g = REGIONS[r], out = 0;
    for (var y = Math.max(0, Math.floor(s / CELL) - g.corner[1]); y <= Math.min(g.cells.length - 1, Math.floor(n / CELL) - g.corner[1]); y++) {
      for (var x = Math.max(0, Math.floor(w / CELL) - g.corner[0]); x <= Math.min(g.cells[y].length - 1, Math.floor(e / CELL) - g.corner[0]); x++) out = Math.max(out, +g.cells[y][x]);
    }
    return out;
  }
  function near(r, x, y) { return level(r, x - 0.006, y - 0.006, x + 0.006, y + 0.006) > 0; }      // a finger's reach (400 m) beyond the square
  function regions(where) { return Object.keys(REGIONS).filter(function (r) { return near(r, where.lng, where.lat); }); }
  function listed(r, where) { return kit.inside(copy.regions[r].zone, where.lng, where.lat); }      // in a forest that has orders on the list
  function at(r, where, reach) {
    var seen = {};
    return orders(r).filter(function (f) {
      var p = f.properties, key = p.unitid === '06' ? [p.ordernum, p.ordername, p.startdate && iso(p.startdate), p.enddate && iso(p.enddate)].join('|') : p.ordernum + p.ordername + p.description + p.startdate;      // there one order can be areas and lines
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
  function dated(r) { return (best(r) === live[r] ? 'list read ' + kit.time(live[r].t) : 'our copy of ' + kit.day(kit.day0(copy.date))) + (failed[r] && !fresh(r) ? '. ' + kit.lost(live[r]) : ''); }
  function since(r) { return best(r) === live[r] ? kit.time(live[r].t).replace(/^on /, '') : kit.day(kit.day0(copy.date)); }
  function cap(s) { return s.charAt(0).toUpperCase() + s.slice(1); }
  // A place whose own rule tells a Forest Service closure (Oregon Dunes, js/permits.js): that rule comes first, and this box speaks of the other orders.
  function settle(box, where) {
    var pop = box.parentNode, rule = pop && pop.querySelector('.permit:not(.permit-state)');
    if (!rule || rule.parentNode !== pop || box.classList.contains('shut-here') || !B.permits || !B.permits.closes(pop, where)) return;
    [].forEach.call(box.querySelectorAll('strong'), function (x) { if (/^Forest Service closures/.test(x.textContent)) x.textContent = 'Other ' + x.textContent; });
    rule.after(box);
  }
  function fill(box, where, reach, waiting, idaho) { list(box, where, reach, waiting, idaho); settle(box, where); }
  function list(box, where, reach, waiting, idaho) {
    var mine = regions(where);
    box.textContent = '';
    box.className = 'shut-box';
    box.hidden = false;
    if (!copy && mine.length) {
      box.hidden = !forest(where) && !unsure(where);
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
        if (fresh(home)) row(box, 'Forest Service closures', 'none listed at this spot. ' + cap(source(home)) + '. It does not hold every order, and camping, fire and other rules are left out here: ' + (REGIONS[home].old ? 'it is mostly fire closures and can be weeks behind, so look at the forest’s own page for alerts.' : 'check with the ranger district.'));
        else if (waiting) row(box, 'Forest Service closures', 'asking for today’s list…');
        else row(box, 'Forest Service closures', 'not known since ' + since(home) + '. ' + kit.lost(live[home]) + '. ' + cap(REGIONS[home].list) + (REGIONS[home].old ? ' as read then has none in force at this spot today' : ' had none at this spot then') + ', but newer ones may exist: ' + (REGIONS[home].old ? 'look at the forest’s own page for alerts.' : 'check with the ranger district.'));
      } else if (forest(where)) row(box, 'Forest Service closures', 'not known here. This map has no list of this forest’s closure orders: look at the forest’s own page for alerts, or ask the ranger district.');
      else if (unsure(where)) row(box, 'Forest Service closures', 'not known here. The land records ' + (B.arrival('land', where) === 'lost' ? 'did not load' : 'are not loaded') + ', so this map cannot tell whether this is a national forest: look at the forest’s own page for alerts, or ask the ranger district.');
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
    row(box, 'Source', cap(used.map(source).join('; ')) + '.' + (waiting ? ' Asking for today’s list…' : used.every(fresh) ? '' : ' ' + kit.lost(live[used[0]]) + ': anything newer is not known.') +
      (used.some(function (r) { return REGIONS[r].legal; }) ? ' It is not a legal document.' : '') + (used.some(function (r) { return REGIONS[r].old; }) ? ' It can be weeks behind the forest’s own page for alerts.' : '') + ' It does not hold every order: the signed order and the signs decide.');
  }
  // No land shapes here, and none on their way: nobody can say that this is not the forest. While they load the popup says so itself (js/map.js)
  function unsure(where) { return /^(lost|off)$/.test(B.arrival('land', where)); }
  function landing(el, where, then) {        // look again each time it changes, as long as the popup is open
    var had = B.arrival('land', where), gone = 0, timer = setInterval(function () {
      gone = el.isConnected ? 0 : gone + 1;
      if (gone > 3) { clearInterval(timer); return; }
      var now = B.arrival('land', where);
      if (now === had) return;
      had = now;
      then();
    }, 500);
  }
  function box(where) {
    if (!B.american(where) || !regions(where).length && !forest(where) && /^(here|none)$/.test(B.arrival('land', where))) return null;
    var el = document.createElement('div'), reach = kit.finger(where), idaho = {}, busy = false;
    fill(el, where, reach, true, idaho);
    setTimeout(function () {      // once it stands in the popup
      settle(el, where);
      var scope = window.PermitCells && window.PermitCells.point(where);
      if (!B.permits || B.permits.ready(scope)) return;
      var again = function () { setTimeout(function () { settle(el, where); }); };
      B.permits.load(scope).then(again, function () {
        document.addEventListener('bcm:permits', function retry() {
          if (el.isConnected && !B.permits.ready(scope)) return;
          document.removeEventListener('bcm:permits', retry);
          if (el.isConnected) again();
        });
      });
    });
    if (!/^(here|none)$/.test(B.arrival('land', where))) landing(el, where, function () { fill(el, where, reach, busy, idaho); });
    if (!regions(where).length) return el;
    busy = true;
    ourCopy().then(function () {
      if (!copy) { busy = false; fill(el, where, reach, false, idaho); return; }
      fill(el, where, reach, true, idaho);
      // Today's list only where it can matter: in a forest that is on it, or where our copy has something.
      var want = regions(where).filter(function (r) { return listed(r, where) || at(r, where, reach).length; });
      return Promise.all([B.closures.here(where)].concat(want.map(today))).then(function (a) { idaho = a[0]; busy = false; fill(el, where, reach, false, idaho); });
    });
    return el;
  }

  // ---- A planned trip (js/plan.js): line, [[lng, lat], ...]; idaho: what B.closures.along said. Promise of null (no such forest on the way) or
  // { names, later, also, fresh, date }; day: the trip's; names: closed today or on that day; later: starts only after it; also: orders the Idaho list has named already. Snow machine orders are left out: the planner has no such machine.
  function along(line, idaho, day) {
    var pts = kit.steps(line), mine = Object.keys(REGIONS).filter(function (r) { return pts.some(function (p) { return near(r, p[0], p[1]); }); });
    if (!mine.length) return Promise.resolve(null);
    return ourCopy().then(function () {
      if (!copy) return { names: [], unknown: true };
      var known = (idaho && idaho.orders) || {};
      function hits(r) {
        return orders(r).filter(function (f) {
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
        var names = {}, also = {}, after = {};
        mine.forEach(function (r) {
          hits(r).forEach(function (f) {
            var p = f.properties, now = force(p), then = [].concat(day || '').some(function (d) { return force(p, d); });
            (known[digits(p.ordernum)] ? also : now || then ? names : after)[kit.named(text(p.ordername) + ' (' + KIND[p.kind] + ')', now, then, p.startdate && later(p) ? utc(p.startdate) : '')] = true;
          });
        });
        return { names: Object.keys(names), later: Object.keys(after), also: Object.keys(also).length, fresh: mine.every(fresh), date: mine.map(source).join('; ') };
      });
    });
  }

  // For js/ride.js: what these orders close to motors on that day (none: today), as closing() in js/closures.js.
  // Not among them: 04-12-328, drawn over the whole Payette forest, closes its abandoned mines and not the roads between them. The popup and a trip still name it.
  var MINES = '412328';
  function force(p, day) {                   // is it in force on that day (none: today)?
    var a = p.startdate ? iso(p.startdate) : '', z = p.enddate ? iso(p.enddate) : '';
    var each = p.temporaltype === 'Seasonal' && a && z > a && p.enddate - p.startdate < 366 * 864e5 && day, d = String(day).slice(5), m = a.slice(5), n = z.slice(5);      // the same weeks of a later year too
    return kit.holds(a, z, day, zones(p)) || !!(each && day > z && (m <= n ? d >= m && d <= n : d >= m || d <= n));
  }
  function closing(day) {
    var out = [];
    if (!copy) return null;
    Object.keys(REGIONS).forEach(function (r) {
      orders(r).forEach(function (f) {
        var p = f.properties;
        if (!p.kind || p.kind === 'snow' || digits(p.ordernum) === MINES) return;
        if (!force(p, day)) return;
        out.push({ polys: polys(f.geometry) });
      });
    });
    return out;
  }

  // ---- Drawing. 'shut-anchor' (js/map.js) keeps the place in the drawing order; the layer's switch is the one of js/closures.js.
  function shapes() {
    var idaho = B.closures.drawn(), out = [];
    Object.keys(REGIONS).forEach(function (r) {
      orders(r).forEach(function (f) {
        var p = f.properties;
        if (!p.kind) return;
        // The same order, drawn as an area from Idaho Parks' list already: left out here, unless ours reaches farther than theirs.
        var i = idaho[digits(p.ordernum)];
        if (i && polys(f.geometry).every(function (q) { return q[0].every(function (c) { return kit.inside(i, c[0], c[1]) || i.some(function (a) { return kit.metres(a[0], c[0], c[1]) <= 60; }); }); })) return;
        out.push({ type: 'Feature', geometry: f.geometry, properties: { kind: p.kind, later: later(p), label: text(p.ordername) + (later(p) ? ' (from ' + utc(p.startdate) + ')' : '') } });
      });
    });
    return { type: 'FeatureCollection', features: out };
  }
  function days() { return kit.today('America/Denver') + kit.today('America/Los_Angeles'); }
  function draw() {
    say();
    painted = days();
    if (!on || !copy || !map.getLayer('shut-anchor')) return;
    if (map.getSource('forest_orders')) { map.getSource('forest_orders').setData(shapes()); return; }
    var mine = B.drawn.closures, low = 0, snow = ['==', ['get', 'kind'], 'snow'], shut = ['==', ['get', 'kind'], 'shut'], soon = ['get', 'later'];
    var color = ['case', shut, L.orderShut.color, L.orderMotor.color], W = ['interpolate', ['linear'], ['zoom'], 7, 1, 12, 2.2, 16, 3];
    map.addSource('forest_orders', { type: 'geojson', data: shapes(), attribution: 'Closure orders: <a href="/sources#forest-orders" target="_blank">USDA Forest Service, ' + Object.keys(REGIONS).map(function (r) { return REGIONS[r].name; }).join(' and ') + '</a>' });
    [{ id: 'order-fill', type: 'fill', source: 'forest_orders', filter: ['==', ['geometry-type'], 'Polygon'], paint: { 'fill-color': color, 'fill-opacity': ['case', ['any', snow, soon], 0, shut, 0.2, 0.12] } },
      { id: 'order-edge', type: 'line', source: 'forest_orders', filter: ['!', snow], layout: { 'line-join': 'round' }, paint: { 'line-color': color, 'line-width': W, 'line-opacity': ['case', soon, 0.45, 1] } },
      { id: 'order-snow', type: 'line', source: 'forest_orders', filter: snow, layout: { 'line-join': 'round' }, paint: { 'line-color': L.orderSnow.color, 'line-width': W, 'line-dasharray': [4, 2.5], 'line-opacity': ['case', soon, 0.45, 1] } },
      { id: 'order-name', type: 'symbol', source: 'forest_orders', minzoom: 11, layout: { 'text-field': ['get', 'label'], 'text-font': B.font, 'text-size': 11.5, 'text-max-width': 9 },
        paint: { 'text-color': color, 'text-halo-color': 'rgba(255,255,255,0.95)', 'text-halo-width': 1.7 } }].forEach(function (l) { l.minzoom = l.minzoom || FAR; map.addLayer(l, map.getLayer('shut-fill') ? 'shut-fill' : 'shut-anchor'); mine.splice(low++, 0, l.id); });      // the list goes from the lowest up: js/map.js puts other layers below its first
    if (B.layers) B.layers.apply();
  }
  var words = kit.heading('orderShut');
  function shows(want) {                     // the regions of which something can be in view
    var v = B.flatBounds();
    return Object.keys(REGIONS).filter(function (r) { return level(r, v.getWest(), v.getSouth(), v.getEast(), v.getNorth()) >= want; });
  }
  // Once a list is here, what it really has in view counts, not the squares.
  function inView() {
    if (!copy) return shows(2);
    var v = B.flatBounds();
    return Object.keys(REGIONS).filter(function (r) {
      return orders(r).some(function (f) {
        var w = Infinity, s = Infinity, e = -Infinity, n = -Infinity;
        if (!f.properties.kind) return false;
        polys(f.geometry).forEach(function (q) { q[0].forEach(function (p) { w = Math.min(w, p[0]); e = Math.max(e, p[0]); s = Math.min(s, p[1]); n = Math.max(n, p[1]); }); });
        return w < v.getEast() && e > v.getWest() && s < v.getNorth() && n > v.getSouth();
      });
    });
  }
  function say() {
    var here = inView(), mine = here, far = map.getZoom() < FAR;
    if (!mine.length) mine = shows(1);
    kit.missing('orders', on && !far && !!here.length && !copy && !getting);
    words.textContent = 'Forest Service' + (!on || !mine.length ? '' : ': ') + (!on || !mine.length ? '' : far ? 'zoom in to see the orders.'
      : (copy ? mine.map(dated).join('; ') : getting ? 'getting the orders…' : here.length ? 'the orders did not load. None are drawn: that does not mean there are none.' : 'our copy of ' + kit.day(kit.day0(COPIED)))
        + (!here.length ? '. No order in this view, but not every order is listed.' : copy ? '. Paler: not started yet.' : ''));
  }
  function look() {
    if (on && copy && painted !== days()) draw();      // a new day: an order may have begun or ended
    if (!on || copy || map.getZoom() < FAR || !shows(2).length) { say(); return; }
    ourCopy().then(say);
    say();
  }
  map.on('moveend', look);
  setInterval(look, 600000);                 // a map left alone over midnight
  B.orders = { turn: function (want) { on = want; if (on) draw(); look(); }, draw: draw, box: box, along: along, closing: closing, covers: function (b) { return Object.keys(REGIONS).some(function (r) { return level(r, b[0], b[1], b[2], b[3]) > 0; }); }, copy: ourCopy, inView: function () { return shows(2).length > 0; } };
  if (B.groups.filter(function (x) { return x.id === 'closures'; })[0].on && map.getLayer('shut-anchor')) B.orders.turn(true);
})();
