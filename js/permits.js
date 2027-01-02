/* Trailcheat: hikes and riding places that need a permit, a pass, a timed entry or a look at the season first, and what each state asks of an
   off-highway vehicle. layers/permits.json holds the rules, each read on its official page on the day it names; tools/check_permits.py tests it. Asked for only when a trail is tapped, saved or planned, or when
   Search is used. The rule is said in the popup, in the GPX and KML files, and under a planned trip.

     B.permits.load()              a promise of the list; it fails when the list did not come, and the next call asks again
     B.permits.show(el, at, props, source, fit)   puts the rules for what was tapped into a popup, now or as soon as they are here. Until then the
                                   popup says "Closures and rules: loading", and that they could not be loaded when they do not come: never nothing
     B.permits.said(props, lines, source, day)   the sentences for a trail or road that runs along these lines, for a file (on the day picked, or today)
     B.permits.state(props, lines, source)  what the state asks of an off-highway vehicle there
     B.permits.alerts()            the places with an "alert": hours or closed ground without an outline (js/place-alerts.js)
     B.permits.trip(lines, kind, day, runs)   the sentences for a trip by this kind of vehicle, by bicycle or on foot: for today and for the day of the trip ("2027-01-02")
     B.permits.tripAlerts(lines, kind, day)   the alerts on its way, for both days
     B.permits.closedGround(lines, day)  true where these lines touch ground that is closed to everyone on that day, or today (a rule with "ground")

   A place is a box, several boxes ("parts") or, for a rule about certain roads or trails, the lines themselves ("way": a trip must run along one of them, not only cross it).

   "wide": the order closes the ground this many metres to both sides of "way" too.
   Ground with an outline of its own ("shape": polygons, each a list of rings, holes after the first) goes by that outline and 30 m beside it, the closed side; "parts" are then only the
   boxes around it. A road in its "clear" is not told the closure, by a tap, a file or a trip (tools/west_mojave.py):
   the tapped line itself must run along it. "tight": the same for a rule about certain roads ("way", their names in "roads"): said on them, not on a road that leaves them. Where the tapped line has no
   name in common with the road, or a trip is told, the words begin with "If this is ...": a closed track beside it must not read as open. A line that BLM itself lists as closed is never taken for
   such a road. "highways": how many of the first lines in "clear" are highways: those free a trip only, because a tapped or saved line that is a highway is known by its kind.

   "onground": one short line for a tap on the ground between the roads and trails of a place that is closed as a whole. It is said only while a closure (or a closed night) of the place holds,
   with the official page; its fees and riding rules stay on the lines. 1: all its words, as on its own land, for a place whose land record leaves gaps inside its outline.

   A rule with "ebike" is said only on trails that carry the same number in their "ebike" (tools/ebikes.py: what BLM's list for class 1 e-bikes says of them).
   A rule with "ride" is about motor vehicles: said on motor trails, roads and motor routes, not on hiking trails, unless it has "foot" too.

   A rule may know its days: [what, words, first day, last day]. "2027-01-21", "2027-02-06" is one time: a closure is told ahead, any other kind from its first
   day, and after the last day it is gone. With "look" behind them the last day is not the agency's end but our own day to look again: from then on the words are that it was
   closed when we read the page. "01-01", "05-15" comes back every year (it may run over New Year); "04-sat1" is the first Saturday of April, "04-sun1" the day after it; "09-mon1" the first Monday of September (Labor Day), "09-tue1" the day after it.
   Behind the days of a yearly closure "dry" or "longer" means that it can go on after its last day, until the road is dry or as long as the agency says: for three months the words ask to check. A date there, "2028-07-31", is the last day of the order itself: from then on the words ask to check first, until somebody has read what came after it. A place whose rules are all over has no words left. An "alert"
   may be such a list too: [[words, first day, last day], ...]; one that comes back every year is said only in its season.

   What must stay: never "you may go", never "no permit needed". A trail that is not in the list has no words from here; a list that did
   not load says so. Links go only to the hosts named here, whatever the file says. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B) return;
  var HOSTS = ['www.nps.gov', 'www.floridastateparks.org', 'home.nps.gov', 'mdhta.com', 'www.parkrec.nd.gov', 'ndlegis.gov', 'www.mohonkpreserve.org', 'www.nynjtc.org', 'www.breakneck.info', 'nnss.gov', 'www.luke.af.mil', 'bmgr.recaccess.com', 'www.haliburtonforest.com', 'rwlt.org', 'www.blackhillstrails.org', 'www.idl.idaho.gov', 'content.govdelivery.com', 'baxterstatepark.org', 'www.vtstateparks.com', 'www.dcr.virginia.gov', 'burningrockwv.com', 'www.law.cornell.edu', 'www.blm.gov', 'roads.dot.ca.gov', 'azdot.gov', 'www.recreation.gov', 'www.parks.ca.gov', 'wildlife.ca.gov', 'coloradosprings.gov', 'dec.ny.gov', 'www.phoenix.gov', 'www.nhstateparks.org',
    'www.visitmaroonbells.com', 'visitglenwood.com', 'havasupaireservations.com', 'gomuirwoods.com', 'sedonashuttle.com', 'www.sgwa.org', 'www.mountwashingtonavalanchecenter.org', 'mt-washington.com',
    'www.grandcountyutah.net', 'udotinput.utah.gov', 'utahfireinfo.gov', 'stateparks.utah.gov', 'recreation.utah.gov', 'ohv.parks.ca.gov', 'www.eldoradocounty.ca.gov', 'cpw.state.co.us', 'azstateparks.com', 'dmv.nv.gov', 'ohv.nv.gov',
    'parksandrecreation.idaho.gov', 'www.oregon.gov', 'dol.wa.gov', 'app.leg.wa.gov', 'www.oria.wa.gov', 'fwp.mt.gov', 'ridenm.dgf.nm.gov', 'dor.sd.gov', 'dmv.ny.gov', 'legislature.maine.gov', 'legislature.vermont.gov', 'www.legislature.mi.gov', 'www.dnr.state.mn.us', 'revisor.mo.gov', 'dmv.nebraska.gov', 'nebraskalegislature.gov', 'ksrevisor.gov', 'docs.legis.wisconsin.gov', 'drive.ky.gov', 'oklahoma.gov', 'www.fs.usda.gov', 'hotspringsoffroadpark.com', 'www.michigan.gov', 'wgfd.wyo.gov', 'www.wildlife.nh.gov', 'biologicaldiversity.org', 'www.azgfd.com', 'parks.nv.gov', 'trailsheaven.com', 'parks.lacounty.gov', 'dnr.wa.gov', 'gardenofgods.com', 'navajonationparks.org',
    'clark.wa.gov', 'cwbi-app.sec.usace.army.mil', 'dot.ca.gov', 'udottraffic.utah.gov', 'wsdot.wa.gov', 'www.codot.gov', 'www.denix.osd.mil', 'www.fortordcleanup.com', 'www.mdt.mt.gov',
    'connect.udot.utah.gov', 'dot.state.wy.us', 'ouraycountyco.gov', 'www.clearcreekcounty.us', 'www.deschutes.org', 'www.lakecountyco.gov', 'www.inyocounty.us', 'www.summitcountyco.gov',
    'dnr.wisconsin.gov', 'www.sanmiguelcountyco.gov', 'www.gunnisoncounty.org', 'www.chaffeecounty.org', 'www.snohomishcountywa.gov', 'parks.wa.gov', 'tpwd.texas.gov', 'www.ncparks.gov', 'wwwapps.emnrd.nm.gov', 'www.parks.marincounty.gov', 'idfg.idaho.gov', 'www.agfc.com', 'wildlife.utah.gov', 'www.fws.gov', 'catalinaconservancy.org', 'www.stancountyparks.com', 'www.pa.gov', 'www.ncleg.gov', 'parks.ky.gov', 'codes.ohio.gov', 'ohiodnr.gov', 'www.leg.state.fl.us', 'www.scstatehouse.gov',
    'www.alea.gov', 'www.outdooralabama.com', 'www.dfa.arkansas.gov', 'arkleg.state.ar.us', 'code.dccouncil.gov', 'dor.georgia.gov', 'malegislature.gov', 'dnr.maryland.gov', 'billstatus.ls.state.ms.us', 'www.nj.gov', 'publications.tnsosfiles.com', 'law.lis.virginia.gov', 'dmv.wv.gov', 'code.wvlegislature.gov', 'wyoleg.gov', 'www.cityofboise.org', 'www.roanokecountyva.gov', 'www.spearheadtrails.com', 'www.breakspark.com', 'windrockpark.com', 'gastateparks.org', 'gfp.sd.gov', 'parks.ny.gov', 'tnstateparks.com', 'www.tn.gov', 'www.landbetweenthelakes.us', 'www.alapark.com', 'dnr.illinois.gov', 'www.ilga.gov', 'www.in.gov'];
  var LOST = 'The list of hikes with permits, timed entry and closures did not load. This hike may need a permit or be closed: check with the land manager.';
  var LOSTRIDE = 'The list of permits, passes and state rules for riding did not load. This place may need one or be closed: check with the land manager and the state.';
  var LOSTLAND = 'The list of permits, fees and closures did not load. This place may need a permit or be closed: check with the land manager.';
  var hikes = null, states = {}, asked = null, lining = false, NEAR = 0.0015;      // a tap may be a little off the line

  function words(x) { return typeof x === 'string' && !!x; }
  function number(x) { return typeof x === 'number' && isFinite(x); }
  function square(b) { return Array.isArray(b) && b.length === 4 && b.every(number) && b[0] < b[2] && b[1] < b[3]; }
  function pages(l) { return !l || Array.isArray(l) && l.every(function (x) { return Array.isArray(x) && words(x[0]) && words(x[1]); }); }
  function rule(s) { return !!s && words(s.say) && words(s.by) && words(s.link) && /^\d{4}-\d\d-\d\d$/.test(s.read) && pages(s.more); }      // of a state
  var YEARLY = /^\d\d-(\d\d|sat1|sun1|mon1|tue1)$/;
  function behind(b, x) { return x === undefined || x === 'look' || (/^(dry|longer)$/.test(x) || /^\d{4}-\d\d-\d\d$/.test(x)) && YEARLY.test(b); }      // what may stand behind the two days
  function days(a, b) { return a === undefined && b === undefined || YEARLY.test(a) && YEARLY.test(b) || /^(\d{4}-\d\d-\d\d)?$/.test(a) && /^\d{4}-\d\d-\d\d$/.test(b); }
  // Today at a place, by its own time zone and not the visitor's clock, as in the planner (VEHICLES.days): two days where the zone is unsure. Looked up once a minute.
  var clocks = new Map(), minute = 0;
  function today(h) {
    var now = Math.floor(Date.now() / 6e4), b = h.box;
    if (now !== minute) { clocks.clear(); minute = now; }
    if (!clocks.has(h)) clocks.set(h, VEHICLES.days(null, [[(b[0] + b[2]) / 2, (b[1] + b[3]) / 2], [b[0], b[1]], [b[2], b[3]]], B));
    return clocks.get(h);
  }
  // Where do its days stand? '' without days, 'now', 'later' (one time, not begun), 'off' (its season is not on), 'over'.
  // day: that day, or the days that today may be there (today(h)): in force on either is in force.
  // more: what stands behind the two days; a date is the last day of the order.
  function fixed(d, y) {      // "09-mon1" in this year: "09-06"
    var w = d.slice(3), one = new Date(Date.UTC(+y, +d.slice(0, 2) - 1, 1)).getUTCDay();
    return !/^[smt]/.test(w) ? d : d.slice(0, 3) + ('0' + (/^s/.test(w) ? 7 - one + (w === 'sun1') : 1 + (8 - one) % 7 + (w === 'tue1'))).slice(-2);
  }
  function ended(more, day) { return /^\d{4}/.test(more || '') && [].concat(day)[0] > more; }
  function stage(a, b, day, more) {
    if (!b) return '';
    var days = [].concat(day || VEHICLES.days()), first = days[0], last = days[days.length - 1];
    if (/^\d{4}/.test(b)) return first > b ? 'over' : a && last < a ? 'later' : 'now';
    if (ended(more, first)) return 'over';
    // Every year: each of the two days is judged for itself, or a closure over New Year would seem off while it is January 1 in the East and still December 31 on the coast
    return days.some(function (d) {
      var from = fixed(a, d.slice(0, 4)), to = fixed(b, d.slice(0, 4)), md = d.slice(5);
      if (to === '02-28') to = '02-29';      // the end of February, as in js/plan-worker.js
      return from <= to ? md >= from && md <= to : md >= from || md <= to;
    }) ? 'now' : 'off';
  }
  // A yearly closure that may go on after its last day: is this day in the three months behind it?
  function after(r, day) {
    if (!/^(dry|longer)$/.test(r[4]) || stage(r[2], r[3], day) !== 'off') return false;
    function ends(n) { var y = new Date(now).getUTCFullYear() - n; return Date.parse(y + '-' + fixed(r[3], y)); }
    var now = Date.parse([].concat(day)[0]), end = ends(0);
    if (end > now) end = ends(1);
    return now - end <= 93 * 864e5;      // the same day as the planner (js/plan-worker.js)
  }
  function beyond(r) {
    var last = new Date(Date.parse('2028-' + r[3])).toLocaleDateString('en-US', { month: 'long', day: 'numeric', timeZone: 'UTC' });
    return r[4] === 'dry' ? 'Also closed after ' + last + ' until the road is dry. ' : 'It can also be closed after ' + last + '. ';
  }
  function long(d) { d = d.split('-'); return new Date(+d[0], +d[1] - 1, +d[2]).toLocaleDateString('en-US', { month: 'long', day: 'numeric', year: 'numeric' }); }
  // The rules that still count, and the places that still have one. An order may be renewed: for a month after its end the words ask to look, and call nothing closed.
  // After our own day to look again they go on asking, until somebody has read the page.
  function current(h, day) {
    day = day || today(h);
    return h.rules.filter(function (r) { return stage(r[2], r[3], day, r[4]) !== 'later' || r[0] === 'Closed'; }).map(function (r) {
      if (after(r, day)) return ['Check first', beyond(r) + r[1]];
      if (r[0] === 'Out of season' && stage(r[2], r[3], day) !== 'now') return ['Season', r[1]];
      if (stage(r[2], r[3], day, r[4]) !== 'over') return r;
      if (ended(r[4], day)) return ['Check first', 'The order we read ran through ' + long(r[4]) + '. Ask whether there is a new one. What we read: ' + r[1]];
      if (r[0] !== 'Closed') return null;
      // A closure of the winter: from October 1 of that year the trip planner counts it as shut again (js/plan-worker.js, "winter")
      if (r[4] === 'look' && [].concat(day)[0] > r[3].slice(0, 4) + '-09-30' && Array.isArray(h.shut) && h.shut.some(function (c) { return c.winter && c.look === r[3]; })) return ['Check first', 'It closes for the winter, and we last read the page on ' + long(h.read) + '. Count on it being closed again until the page says otherwise. What we read: ' + r[1]];
      if (r[4] === 'look') return ['Check first', 'Closed when we read the page on ' + long(h.read) + '. Check whether it has opened. What we read: ' + r[1]];
      return Date.parse([].concat(day)[0]) - Date.parse(r[3]) < 31 * 864e5 && ['Check first', 'A closure here was to end on ' + long(r[3]) + '. We have not read since whether it was made longer.'];
    }).filter(Boolean);
  }
  function all(day) { return (hikes || []).filter(function (h) { return current(h).length || day && current(h, day).length; }); }
  function shut(r, h) { return r[0] === 'Night' || r[0] === 'Closed' && !/^(later|off|over)$/.test(stage(r[2], r[3], today(h), r[4])); }
  // Who a closure is for, where it is not for everyone on foot too: never a bare "Closed". whom: the rule's own words, where the order excepts some vehicles or people
  function whom(h) { return h.whom ? ' to ' + h.whom : !h.ride || h.foot ? '' : h.bike ? ' to vehicles' : ' to motor vehicles'; }
  function at_(h, s) { return !h.where ? s : h.where + ': ' + (/^.[a-z]/.test(s) ? s.charAt(0).toLowerCase() + s.slice(1) : s); }      // "If this is Camp Rock Road: closed now to motor vehicles", "...: permit on January 1, 2027"
  function label(r, h, at) { return at_(h, bare(r, h, at)); }
  function bare(r, h, at) {
    var s = r[0] === 'Closed' && r[2] !== undefined ? stage(r[2], r[3], today(h), r[4]) : '', to = whom(h);
    if (r[0] === 'Out of season') return 'Out of season now';      // current() calls it "Season" on any other day
    if (r[0] === 'Closed' && !/^(off|later)$/.test(s) && beyondIt(h, at)) return 'Closed on another part of it' + to;
    return s === 'now' ? 'Closed now' + to : s === 'off' ? 'Closed part of the year' + to : s === 'later' ? 'Closes' + to + (to ? ' on ' : ' ') + long(r[2]) : r[0] + (/^Closed/.test(r[0]) ? to : '');
  }
  // The rules of a place for a trip: only what holds on its day (a trip without a day, or on a day gone by: today). Only a closure whose days are known is called closed on a day.
  function planned(h, day) {
    var now0 = today(h), same = !day || day <= now0[0], on = same ? 'today' : 'on ' + long(day);
    return h.rules.map(function (r) {
      var then = stage(r[2], r[3], same ? now0 : day, r[4]), one = { rules: [r], read: h.read, box: h.box, shut: h.shut };
      if (then === 'over') return same ? current(one) : current(one, day).map(function (x) { return [x[0] + ' for ' + long(day), x[1]]; });
      if (after(r, same ? now0 : day)) return [['Check first' + (same ? '' : ' for ' + long(day)), beyond(r) + r[1]]];
      if (!r[3]) return [[r[0] === 'Closed' && !h.ground ? 'Closure without dates' : r[0], r[1]]];
      if (r[0] === 'Out of season' && then === 'off') return [['Season', r[1]]];
      if (r[0] !== 'Closed') return then === 'later' ? [] : [[r[0] + (then === 'off' ? ' part of the year' : r[3].length > 9 ? ' until ' + long(r[3]) : ' ' + on), r[1]]];
      return [[then === 'now' ? 'Closed ' + on : then === 'off' ? 'Closed part of the year' : 'Closes ' + long(r[2]), r[1]]];
    }).reduce(function (a, b) { return a.concat(b); }, []);
  }
  function alert(h, day, nearby) {
    day = day || today(h);
    if (typeof h.alert === 'string') return h.rules.some(function (r) { return stage(r[2], r[3], day, r[4]) !== 'over'; }) ? h.alert : '';
    return (h.alert || []).filter(function (a) {
      return ended(a[3], day) || !/^(over|off)$/.test(stage(a[1], a[2], day)) || after([0, 0, a[1], a[2], a[3]], day);
    }).map(function (a) {
      var rule = [0, 0, a[1], a[2], a[3]];
      var note = ended(a[3], day) ? 'Check first: the order we read ran through ' + long(a[3]) + (nearby ? '. ' : '. It said: ') :
        after(rule, day) ? 'Check first: ' + beyond(rule) : '';
      // Keep the place first on the riding card, including when an order has expired.
      if (nearby && note) return a[0] + ' ' + note.trim();
      return note + a[0];
    }).join(' ');
  }
  function sound(h) {
    return !!h && Array.isArray(h.names) && h.names.length > 0 && h.names.every(words) && square(h.box) && [h.ride, h.foot, h.bike, h.along, h.trails, h.water, h.ground, h.tight].every(function (x) { return x === undefined || x === 1; }) && (h.ebike === undefined || number(h.ebike)) && (h.highways === undefined || number(h.highways)) && (h.roads === undefined || Array.isArray(h.roads) && Array.isArray(h.way) && h.roads.length === h.way.length && h.roads.every(words)) && (!h.parts || Array.isArray(h.parts) && h.parts.length > 0 && h.parts.every(square)) &&
      Array.isArray(h.rules) && h.rules.length > 0 && h.rules.every(function (r) { return Array.isArray(r) && words(r[0]) && words(r[1]) && days(r[2], r[3]) && behind(r[3], r[4]); }) && [h.way, h.clear, h.alertway].every(function (l) { return !l || Array.isArray(l) && l.length > 0 && l.every(function (w) { return Array.isArray(w) && w.length > 1 && w.every(function (q) { return Array.isArray(q) && number(q[0]) && number(q[1]); }); }); }) && (h.whom === undefined || words(h.whom)) && (h.onground === undefined || h.onground === 1 || words(h.onground)) && (h.wide === undefined || h.way && number(h.wide) && h.wide > 0 && h.wide < 400) &&
      words(h.by) && words(h.area) && /^\d{4}-\d\d-\d\d$/.test(h.read) && (h.from === undefined || words(h.from)) && (h.alert === undefined || words(h.alert) || Array.isArray(h.alert) && h.alert.length > 0 && h.alert.every(function (a) { return Array.isArray(a) && words(a[0]) && days(a[1], a[2]) && behind(a[2], a[3]); })) && [h.alertfor, h.clearfor].every(function (l) { return !l || Array.isArray(l) && l.every(words); }) && (!h.shape || Array.isArray(h.shape) && h.shape.length > 0 && h.shape.every(function (p) { return Array.isArray(p) && p.length > 0 && p.every(function (l) { return Array.isArray(l) && l.length > 3 && l.every(function (q) { return Array.isArray(q) && number(q[0]) && number(q[1]); }) && l[0][0] === l[l.length - 1][0] && l[0][1] === l[l.length - 1][1]; }); })) && (!h.marks || Array.isArray(h.marks) && h.marks.every(function (m) { return Array.isArray(m) && number(m[0]) && number(m[1]) && words(m[2]) && days(m[3], m[4]); })) && [h.not, h.long, h.land].every(function (l) { return !l || Array.isArray(l) && l.every(words); }) && pages(h.more) &&
      (!h.aka || Array.isArray(h.aka) && h.aka.every(function (a) { return Array.isArray(a) && words(a[0]) && number(a[1]) && number(a[2]); }));
  }
  var savedNotice = '', retrySaved = 0;
  // The state lines in border squares, for B.statesAt. No rule waits for them: until they are here a border square names the rule of each of its states, and an open popup
  // is filled again when they come (bcm:borders). A failed try is made again with the next popup.
  function borders() {
    if (B.borders || lining) return;
    var stop = new AbortController(), late = setTimeout(function () { stop.abort(); }, 30000);
    lining = true;
    fetch('layers/borders.json', { cache: 'no-cache', signal: stop.signal }).then(function (r) {
      if (!r.ok || r.headers.get('X-No-Signal')) throw new Error('borders');
      return r.json();
    }).then(function (d) {
      if (!d || d.v !== 1 || !d.areas) throw new Error('borders');
      B.borders = d.areas;
      document.dispatchEvent(new Event('bcm:borders'));
    }).catch(function () {}).then(function () { clearTimeout(late); lining = false; });
  }
  var cells = window.PermitCells && window.PermitCells.create('', sound), full = false, aliases = null;
  var savedCoverage = null;
  function ready(scope) {
    return full || !!hikes && (savedCoverage ? savedCoverage(scope) : !!cells && cells.ready(scope));
  }
  function noticeFor(day) {
    return (day ? 'Closures as saved on ' + long(day) : 'Saved closures, the day is not known') + ', a newer list did not come.';
  }
  function load(scope) {
    if (full || !cells) return legacy();
    return cells.directory().then(function (index) {
      if (!index) return legacy();
      if (!Object.keys(index.states).every(function (c) { return rule(index.states[c]); })) throw new Error('State rules');
      var day = cells.saved();
      if (!aliases) {
        aliases = index.aliases.map(function (a) { return { area: a[0], aka: a[1] }; });
        document.dispatchEvent(new Event('bcm:permit-aliases'));
      }
      if (scope && !scope.boxes.length && !scope.area) return aliases;
      if (!savedCoverage && ready(scope)) return hikes;
      return cells.read(scope).then(function (rows) {
        if (!rows) return legacy();
        if (full) return hikes;
        savedCoverage = null;
        states = index.states;
        savedNotice = day === null ? '' : noticeFor(day);
        hikes = cells.loaded();
        document.dispatchEvent(new Event('bcm:permits'));
        return hikes;
      });
    }).catch(function () {
      return cells.readSaved(scope).then(function (copy) {
        if (full) return hikes;
        if (!copy || !copy.rows.length || !Object.keys(copy.states).every(function (c) { return rule(copy.states[c]); })) return legacy();
        savedCoverage = copy.covers;
        states = copy.states;
        savedNotice = noticeFor(copy.day);
        hikes = copy.rows;
        document.dispatchEvent(new Event('bcm:permits'));
        return hikes;
      }, legacy);
    });
  }
  function legacy() {
    if (asked) return asked;
    if (full && (!savedNotice || Date.now() < retrySaved)) return Promise.resolve(hikes);
    if (savedNotice) retrySaved = Date.now() + 60000;
    var stop = new AbortController(), late = setTimeout(function () { stop.abort(); }, 15000);
    borders();
    asked = fetch('layers/permits.json', { cache: 'no-cache', signal: stop.signal }).then(function (r) {
      if (!r.ok) throw new Error('permits');
      var notice = r.headers.get('X-No-Signal') ? noticeFor(VEHICLES.savedDay(r.headers)) : '';
      return r.json().then(function (d) { return { data: d, notice: notice }; });
    }).then(function (result) {
      var d = result.data;
      if (!d || d.v !== 1 || !Array.isArray(d.hikes) || !d.hikes.length || d.count !== undefined && d.count !== d.hikes.length || !d.hikes.every(sound) || !d.states || !Object.keys(d.states).length || !Object.keys(d.states).every(function (c) { return rule(d.states[c]); })) throw new Error('permits');
      savedNotice = result.notice;
      retrySaved = savedNotice ? Date.now() + 60000 : 0;
      hikes = d.hikes; states = d.states; full = true;
      document.dispatchEvent(new Event('bcm:permit-aliases'));
      document.dispatchEvent(new Event('bcm:permits'));
      return hikes;
    });
    asked = asked.catch(function (e) { if (full) return hikes; throw e; });
    asked.then(function () { clearTimeout(late); asked = null; }, function () { clearTimeout(late); asked = null; });
    return asked;
  }

  // ---- Which rules are meant
  function inBox(b, at, d) { return at[0] >= b[0] - d && at[0] <= b[2] + d && at[1] >= b[1] - d && at[1] <= b[3] + d; }
  function boxes(h) { return h.parts || [h.box]; }      // a long or slanting place is held by several boxes
  // Is this spot in the outline, or within so many metres of it?
  var frames = new WeakMap(), EDGE = 30;
  function frame(l) {
    if (!frames.has(l)) frames.set(l, l.reduce(function (b, c) { return [Math.min(b[0], c[0]), Math.min(b[1], c[1]), Math.max(b[2], c[0]), Math.max(b[3], c[1])]; }, [Infinity, Infinity, -Infinity, -Infinity]));
    return frames.get(l);
  }
  function outlined(h, q, d) {
    return h.shape.some(function (poly) {
      var odd = false, close = false, r = d / 60000;      // r: in degrees, more than enough up to 57 north
      if (!inBox(frame(poly[0]), q, r)) return false;
      poly.forEach(function (ring) {
        for (var i = 1; i < ring.length; i++) {
          var a = ring[i - 1], b = ring[i];
          if (a[1] > q[1] !== b[1] > q[1] && q[0] < (b[0] - a[0]) * (q[1] - a[1]) / (b[1] - a[1]) + a[0]) odd = !odd;
          if (!close && d && Math.min(a[1], b[1]) - r < q[1] && Math.max(a[1], b[1]) + r > q[1] && Math.min(a[0], b[0]) - r < q[0] && Math.max(a[0], b[0]) + r > q[0]) close = off(q, [a, b]) <= d;
        }
      });
      return odd || close;
    });
  }
  function holds(h, q) { return h.shape ? outlined(h, q, EDGE) : boxes(h).some(function (b) { return inBox(b, q, 0); }); }
  function off(q, w) {      // metres from a point to a line, on ground as flat as a map is here
    var k = Math.cos(q[1] * Math.PI / 180) * 111320, best = Infinity;
    for (var i = 1; i < w.length; i++) {
      var ax = (w[i - 1][0] - q[0]) * k, ay = (w[i - 1][1] - q[1]) * 111320, dx = (w[i][0] - q[0]) * k - ax, dy = (w[i][1] - q[1]) * 111320 - ay, n = dx * dx + dy * dy;
      var t = n ? Math.max(0, Math.min(1, -(ax * dx + ay * dy) / n)) : 0;
      best = Math.min(best, Math.hypot(ax + t * dx, ay + t * dy));
    }
    return best;
  }
  function away(h, q) { return inBox(h.box, q, NEAR) ? nearest(q, h.way) : Infinity; }
  // The step of the tapped line that is nearest to the finger: [from, to, the spot on it]. None for a tap on open ground or a pin.
  function step(at, lines) {
    var k = Math.cos(at[1] * Math.PI / 180), best = null, least = Infinity;
    (lines || []).forEach(function (l) {
      for (var i = 1; i < l.length; i++) {
        var a = l[i - 1], b = l[i], dx = (b[0] - a[0]) * k, dy = b[1] - a[1], n = dx * dx + dy * dy, d = off(at, [a, b]);
        if (n && d < least) { least = d; best = [a, b, between(a, b, Math.max(0, Math.min(1, ((at[0] - a[0]) * k * dx + (at[1] - a[1]) * dy) / n)))]; }
      }
    });
    return best;
  }
  function barred(p) { return !!p && (p.kind === 'closed' || /^BLM: closed to/i.test(p.note || '')); }      // BLM's own list says so: not a county road
  function named(h) { return h.clear ? h.clear.slice(h.highways || 0) : []; }
  // Has this line a name in common with a road? "Camp Rock Rd" is Camp Rock Road.
  function shares(p, road) {
    function core(n) { return window.VEHICLES.core(String(n || '').replace(/^\w+: /, '')); }      // one way for the map and the planner
    var all = [];
    [p && p.name, p && p.id, p && p.also].forEach(function (n) { all = all.concat(window.VEHICLES.parts(n)); });      // the planner writes "Name (SR 128)"
    return all.some(function (n) { return core(n) && core(n) === core(road); });
  }
  // The same rule, saying which road is meant. on: does what was tapped, saved or planned run along these lines? p: its record. (A trip: tread().)
  function worded(h, on, p) {
    if (!h.tight || !h.roads) return h;
    var seen = h.roads.filter(function (r, i) { return h.roads.indexOf(r) === i && on(h.way.filter(function (w, j) { return h.roads[j] === r; })); });
    if (!seen.length || p && seen.concat(h.names).some(function (r) { return shares(p, r); })) return h;
    return Object.assign({}, h, { where: (p ? 'If this is ' : 'Where the trip stays on ') + seen.join(' or ') });
  }
  function here(h, at, lines, p) {
    var s = h.shape || h.tight ? step(at, lines) : null;
    if (h.tight && barred(p)) return false;
    if (h.tight && s) return runs(s[0], s[1], h.way, s[2]);      // the road itself, not one that leaves it
    if (h.way) return away(h, at) < 160;
    if (h.shape) return s ? outlined(h, s[2], EDGE) && (barred(p) || !runs(s[0], s[1], named(h), s[2])) : outlined(h, at, EDGE);
    // closed ground: beside its boxes a tap still counts, but not one on a road or trail that the order leaves out (25 m). Inside a box always.
    var near = h.ground && h.clear && nearest(at, h.clear) <= 25 ? 0 : NEAR;
    return boxes(h).some(function (b) { return inBox(b, at, near); });
  }
  // An order that closes the ground beside its road or trail as well ("wide", in metres): a tap there counts, but not one on the trail that the order leaves out
  function strip(h, at) { var d = h.wide ? away(h, at) : Infinity; return d <= h.wide && !(h.clear && nearest(at, h.clear) <= Math.min(25, d)); }
  // Tapped on a trail of which only another stretch is closed (the boxes in "shut", which the planner goes by)?
  function beyondIt(h, at) {
    if (!at || h.way || h.ground || !Array.isArray(h.shut) || !h.shut.every(function (s) { return !!s && Array.isArray(s.in) && s.in.every(function (b) { return Array.isArray(b) && b.length === 4; }); })) return false;
    return !h.shut.some(function (s) { return s.in.some(function (b) { return inBox(b, [at.lng, at.lat], 0.0003); }); });
  }
  function inside(h, x) { return h.way ? h.way.some(function (w) { return touches(x, w); }) : boxes(h).some(function (b) { return x[0] <= b[2] && x[2] >= b[0] && x[1] <= b[3] && x[3] >= b[1]; }); }
  // A road or trail the order leaves out ("clear", for every trip or for the kinds in "clearfor"). A trip is not told of the closure beside it where it keeps to that line, a point of it where it is on it.
  function left(h, kind) { return h.clear && (!h.clearfor || h.clearfor.indexOf(kind) >= 0) ? h.clear : null; }
  // cap: farther away does not matter (metres), so most of a long list needs no measuring.
  function nearest(at, lines, cap) {
    var k = Math.cos(at[1] * Math.PI / 180) * 111320, best = cap || Infinity;
    lines.forEach(function (w) {      // a long list: only the lines whose frame is nearer than the best so far
      if (lines.length > 8) { var f = frame(w); if (Math.hypot(Math.max(f[0] - at[0], at[0] - f[2], 0) * k, Math.max(f[1] - at[1], at[1] - f[3], 0) * 111320) > best) return; }
      best = Math.min(best, off(at, w));
    });
    return best;
  }
  // Is one of these lines within 30 m of this spot, going the same way as the step it is on (45 degrees)?
  function runs(o, q, lines, at) {
    return lines.some(function (w) { return (lines.length < 9 || inBox(frame(w), at, 30 / 60000)) && w.some(function (c, i) { return i && off(at, [w[i - 1], c]) < 30 && along(o, q, [[w[i - 1], c]], at, 0.7); }); });
  }
  function spared(o, q, h, at, kind) {      // o to q: the step of the trip this spot is on; none for a single point
    var free = left(h, kind), d = free ? nearest(at, free, o ? 31 : 0) : Infinity;
    if (!o) return d < (h.way ? away(h, at) : h.shape ? EDGE : 15);
    // the two maps' lines lie a little apart, and in a hairpin the next leg can be nearer: any piece of it within 30 m that goes the same way (45 degrees) will do
    return d < 30 && (!h.way || d <= away(h, at) + 3) && runs(o, q, free, at);
  }
  function along(a, b, lines, at, cos) {      // does this step of the trip go the way the line goes there (within 30 degrees, or as cos says)?
    var k = Math.cos(at[1] * Math.PI / 180), dx = (b[0] - a[0]) * k, dy = b[1] - a[1], best = Infinity, same = false;
    lines.forEach(function (w) {
      for (var i = 1; i < w.length; i++) {
        var d = off(at, [w[i - 1], w[i]]), x = (w[i][0] - w[i - 1][0]) * k, y = w[i][1] - w[i - 1][1];
        var goes = Math.abs(dx * x + dy * y) >= (cos || 0.866) * Math.hypot(dx, dy) * Math.hypot(x, y);
        if (d < best - 1 || d < best + 1 && goes) { same = goes; best = Math.min(best, d); }
      }
    });
    return same;
  }
  // Which of these places does a trip come through? One that is a road counts where the trip runs along it for 40 m or more, however long the rest of the trip is (a shorter trip: for most of it): every
  // step belongs to the nearest such road within 60 m (the agencies' lines and the trip's roads lie a little apart). Crossing it is not enough. A point the visitor set on it (30 m) is.
  function met(list, lines, kind) {
    var ways = list.filter(function (h) { return h.way && lines.some(function (l) { return l.some(function (q, i) { return inBox(h.box, q, NEAR) || i && touches(h.box, [l[i - 1], q]); }); }); });
    var sum = ways.map(function () { return 0; }), whole = 0;
    if (ways.length) lines.forEach(function (l) {
      l.forEach(function (q, i) {
        var point = l.length < 2, o = i ? l[i - 1] : q, m = i ? metres(o, q) : point ? 1 : 0, n = Math.min(8000, Math.ceil(m / 10));
        if (!point) whole += m;
        for (var k = 0; k < n; k++) {
          var at = between(o, q, (k + 0.5) / n), d = ways.map(function (h) { return spared(point ? null : o, q, h, at, kind) ? Infinity : away(h, at); }), min = Math.min.apply(null, d);
          if (/^(foot|bicycle)$/.test(kind)) ways.forEach(function (h, j) { if (h.wide && d[j] <= h.wide) { sum[j] += point ? 40 : m / n; d[j] = Infinity; } });      // the strip beside it is closed too, whichever way the trip crosses it
          if (min > (point ? 30 : 60)) continue;
          d.forEach(function (x, j) { if (x <= min + (point ? 1 : 6) && (point || along(o, q, ways[j].way, at))) sum[j] += point ? 40 : m / n; });
        }
      });
    });
    return list.filter(function (h) { return h.way ? ways.indexOf(h) >= 0 && sum[ways.indexOf(h)] > 0 && sum[ways.indexOf(h)] >= Math.min(39.9, whole * 0.6) : lines.some(function (l) { return meets(h, l) && (h.ground || !left(h, kind) || strays(h, l, kind)); }); });
  }
  // A trip's rules. runs: its way, cut by the names of its roads ({ name, line }; no name: a road without one, or a line drawn by hand). Only two kinds of rule look at the names:
  // - about certain roads ("tight"): said where a run has the road's name, or a run without a name keeps to it for 150 m (15 m beside it, the same way). Another name: another road. Never for a point alone.
  // - closed ground with an outline: its county roads free only the runs that have their name; one without a name frees itself within 15 m, not 30.
  // Every other closure goes by its place alone: a road's name differs from map to map, and a closed road must not slip through for that.
  function trod(list, lines, kind, runs) {
    runs = (runs || lines.map(function (l) { return { name: '', line: l }; })).filter(function (r) { return r.line.length > 1; });
    var plain = met(list.filter(function (h) { return !h.tight; }), lines, kind);
    return list.map(function (h) {
      if (h.tight) return tread(h, runs, kind);
      return plain.indexOf(h) >= 0 || h.shape && h.clear && runs.some(function (r) { return beside(h, r, kind); }) ? h : null;
    }).filter(Boolean);
  }
  function tread(h, runs, kind) {
    var roads = h.roads || [], own = h.names.filter(function (n) { return n !== '*'; }), sure = [], maybe = [];
    roads.forEach(function (road, i) {
      if (roads.indexOf(road) !== i) return;
      var way = h.way.filter(function (w, j) { return roads[j] === road; }), one = Object.assign({}, h, { way: way });
      // A name of the place that is another of its roads says nothing about this one: the notice names only the road the trip is on
      var other = roads.filter(function (n) { return n !== road; });
      var same = runs.filter(function (r) { return r.name && (shares(r, road) || !other.some(function (n) { return shares(r, n); }) && own.some(function (n) { return shares(r, n); })); }).map(function (r) { return r.line; });
      if (same.length && met([one], same, kind).length) sure.push(road);
      else if (runs.reduce(function (sum, r) { return sum + (r.name ? 0 : kept(way, r.line, 15)); }, 0) >= 150) maybe.push(road);
    });
    if (!sure.length && !maybe.length) return null;
    var label = sure.length ? 'On ' + sure.join(' and ') : 'If you go on ' + maybe.join(' or ');
    return Object.assign({}, h, { where: label });
  }
  // How many metres does this line keep to one of these, within so many metres and going the same way?
  function kept(way, l, d, test) {
    var sum = 0, near = way.map(frame).reduce(function (a, f) { return [Math.min(a[0], f[0]), Math.min(a[1], f[1]), Math.max(a[2], f[2]), Math.max(a[3], f[3])]; }), pad = d / 60000;
    l.forEach(function (q, i) {
      if (!i) return;
      var o = l[i - 1];
      if (Math.min(o[0], q[0]) > near[2] + pad || Math.max(o[0], q[0]) < near[0] - pad || Math.min(o[1], q[1]) > near[3] + pad || Math.max(o[1], q[1]) < near[1] - pad) return;      // a long trip far from this road costs nothing
      var m = metres(o, q), n = Math.min(8000, Math.ceil(m / 5));
      for (var k = 0; k < n; k++) { var at = between(o, q, (k + 0.5) / n); if (nearest(at, way) <= d && along(o, q, way, at) && (!test || test(at))) sum += m / n; }
    });
    return sum;
  }
  // Closed ground: a run beside a county road that is not that road
  function beside(h, r, kind) {
    var roads = (hikes || []).filter(function (x) { return x.tight && x.link === h.link; }), county = named(h), own = [];
    if (!county.length || !h.highways || !meets(h, r.line)) return false;
    var high = h.clear.slice(0, h.highways);
    roads.forEach(function (x) { (x.roads || []).forEach(function (n, i) { if (shares(r, n)) own.push(x.way[i]); }); });      // only the road of that name, not any county road
    if (r.name) return strays(Object.assign({}, h, { clear: high.concat(own) }), r.line, kind);
    return kept(county, r.line, 30, function (at) { return outlined(h, at, 0) && nearest(at, county) > 15 && nearest(at, high) > 30; }) >= 20;
  }
  function metres(o, q) { return Math.hypot((q[0] - o[0]) * Math.cos(q[1] * Math.PI / 180), q[1] - o[1]) * 111320; }
  function between(o, q, t) { return [o[0] + (q[0] - o[0]) * t, o[1] + (q[1] - o[1]) * t]; }
  // Does this line leave the road that the order leaves out, inside the closed boxes? 12 m another way are a turn, less is how two maps of one road differ.
  function strays(h, l, kind) {
    var other = 0;
    return l.some(function (q, i) {
      if (l.length > 1 && !i) return false;
      var o = i ? l[i - 1] : null, m = o ? metres(o, q) : 0, n = Math.min(8000, Math.max(1, Math.ceil(m / 4)));
      for (var k = 0; k < n; k++) {
        var at = o ? between(o, q, (k + 0.5) / n) : q;
        if (!holds(h, at) || spared(o, q, h, at, kind)) other = 0;
        else if (!o || nearest(at, left(h, kind), 31) >= 30 || (other += m / n) >= 12) return true;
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
    if (h.shape) return line.some(function (p, i) {      // in steps of about 20 m, so none slips over the 30 m beside it
      var o = i ? line[i - 1] : p, n = Math.min(8000, Math.max(1, Math.ceil(metres(o, p) / 20)));
      for (var k = 1; k <= n; k++) if (outlined(h, between(o, p, k / n), EDGE)) return true;
      return false;
    });
    return h.way ? line.some(function (q) { return away(h, q) < 60; }) : boxes(h).some(function (b) {
      return h.ground ? line.some(function (p, i) { return crosses(b, i ? line[i - 1] : p, p); }) : touches(b, line);
    });
  }
  function ruled(lines) {      // the rules of every state these lines come through
    return B.statesAlong(lines).map(function (c) {
      var s = stateRule(c);
      return 'State rule: ' + s.say + (s.link ? ' ' + age(s) + (link(s.link) ? ' ' + s.link : '') : '');
    });
  }
  function date(h) { var d = h.read.split('-'); return new Date(+d[0], +d[1] - 1, +d[2]); }
  function day(h) { return date(h).toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }); }
  function stale(h) { return Date.now() - date(h) > 120 * 864e5; }
  function age(h) {
    return (h.from || 'Read on the official page on ' + day(h) + '.') +      // from: whose words, where it was not simply an official page
       (stale(h) ? ' That is more than four months ago, so it may be out of date.' : '') + ' Rules change: check the official page before you go.';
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
  function sentence(h, rules) { return (rules || current(h)).map(function (r) { var to = whom(h); return at_(h, to ? r[0].replace(/^Closes /, 'Closes' + to + ' on ') : r[0]) + (/^Closed/.test(r[0]) ? whom(h) : /^Closure/.test(r[0]) ? whom(h).replace(' to ', ' for ') : '') + (r[0] === 'Closed' && stage(r[2], r[3], today(h)) === 'later' ? ' from ' + long(r[2]) : '') + ': ' + r[1]; }).join(' ') + ' ' + age(h) + (link(h.link) ? ' ' + h.link : ''); }

  // ---- The popup
  function line(box, k, v) {
    var p = document.createElement('p'), b = document.createElement('strong');
    b.textContent = k + ': ';
    p.append(b, v);
    box.appendChild(p);
  }
  function proof(box, h, once, open) {      // the day it was read, and its pages. once: another rule below says the same day
    var small = document.createElement('p');
    small.className = 'permit-read';
    if (open && stale(h)) {
      var warning = document.createElement('p');
      warning.className = 'permit-read';
      warning.textContent = 'Read more than four months ago. This rule may be out of date.';
      open.appendChild(warning);
    }
    small.textContent = age(h);
    if (!once) box.appendChild(small);
    [['Official page: ' + h.by, h.link]].concat(h.more || []).forEach(function (l, i) {
      if (!link(l[1])) return;
      var a = document.createElement('a');
      a.href = l[1]; a.textContent = l[0]; a.rel = 'noopener noreferrer'; a.target = '_blank'; a.className = 'site-link';
      (open && !i ? open : box).appendChild(a);
    });
  }
  function fill(box, found, at) {
    box.textContent = '';
    box.className = 'permit';
    if (box.parentNode && found.some(function (h) { return h.id === 'haliburton-forest'; })) box.parentNode.querySelectorAll('[data-pass="haliburton"]').forEach(function (x) { x.remove(); });
    if (box.parentNode) box.parentNode.querySelectorAll('[data-court]').forEach(function (x) { if (found.some(function (h) { return h.link === x.dataset.court && /court order/.test(h.by); })) x.remove(); });
    // A place that reaches over two squares stands in the list once for each: its words are said once
    var seen = {};
    found = found.filter(function (h) {
      var k = JSON.stringify([h.link, h.where, current(h).map(function (r) { return [label(r, h, at), r[1]]; })]);
      return !seen[k] && (seen[k] = true);
    });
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
        } else line(box, label(r, h, at), r[1]);
      });
      proof(all, h, found.slice(i + 1).some(function (x) { return x.read === h.read; }), box);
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
  function wait(el, lost, then, fit, box, scope) {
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
    load(scope).then(come, function () {
      say('could not be loaded. ' + lost.replace(/^.*? did not load\. /, ''));
      document.addEventListener('bcm:permits', function retry() {
        if (el.isConnected && !ready(scope)) return;
        document.removeEventListener('bcm:permits', retry);
        if (el.isConnected) come();
      });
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
  function listed(h, p) { return !h.ebike || !!p && p.ebike === h.ebike; }
  // Closed as a whole, tapped between its roads and trails: the place with its one short line, for as long as the closure holds. Otherwise null, and no word about fees and riding rules.
  function onGround(h, at, p, source) {
    var spot = [at.lng, at.lat];
    if (!h.onground || p.kind === 'Private land' || (source === 'search' ? driving(source, p) || /^(Hiking|Bicycle) trail|^(Town or place|Road or street|Airport)/.test(p.kind || '') : /^(trails|mvum_roads|mvum_trails|roads_added|sites)$/.test(source))) return null;
    if (!(h.shape ? outlined(h, spot, 0) : boxes(h).some(function (b) { return inBox(b, spot, 0); }))) return null;
    if (h.onground === 1) return h;
    var days = today(h), one = null;
    h.rules.some(function (r) {
      var then = stage(r[2], r[3], days, r[4]);
      if (!/^(Closed|Night)$/.test(r[0]) || then === 'later' || then === 'off' && !after(r, days)) return false;
      one = Object.assign({}, h, { rules: [[r[0], h.onground].concat(r.slice(2))], more: [] });
      if (!current(one).length) one = null;
      return !!one;
    });
    return one;
  }
  // What a tap here says of this place: all its rules, the one line for its ground, or nothing
  function told(h, at, p, source, lines) { return matches(h, at, p, source, lines) ? h : onGround(h, at, p, source); }
  function matches(h, at, p, source, lines) {
    var search = source === 'search', drives = driving(source, p), spot = [at.lng, at.lat];
    var walks = search && /^(Hiking|Bicycle) trail/.test(p.kind || '');
    if (h.ground && here(h, spot) || strip(h, spot)) return true;      // closed to everyone: the place itself answers, whatever was tapped there and whatever is switched off
    if (!search && !/^(trails|mvum_roads|mvum_trails|roads_added|sites)$/.test(source) && !ground(source)) return false;
    if ((search ? drives || walks : source !== 'sites' && !ground(source)) && !about(h, drives)) return false;
    if (!kinds(h, source) || !listed(h, p)) return false;
    // A long trail known by one point: named in the rule itself, in its own square.
    if (search && !p.box && h.area === p.area && (h.long || []).some(function (n) { return B.bare(n) === B.bare(p.name || ''); })) return true;
    if (p.box && search ? inside(h, p.box) && called(h, p, true) : here(h, spot, lines, p) && (ground(source) ? grounds(h, p, source) : called(h, p, search))) return true;
    // A Search pin gets the rules for everything around its point, as a tap there does: on a road or trail those with "*", on another pin those for the ground.
    // Search calls a dirt road without a record "Road or street": inside a vehicle recreation area it is one of the area's own, as a tap on it says (its highways are not)
    if (search && /^Road or street/.test(p.kind || '') && h.ride && h.names.indexOf('*') >= 0 && (h.land || []).some(function (n) { return /State Vehicular Recreation Area$/.test(n); }) && !/\b(highway|hwy|freeway|interstate|(state|county|us) (route|road)|(us|sr|ca|s|i)[ -]?\d+)\b/i.test(p.name || '') && called(h, p, false) && here(h, spot)) return true;
    return search && here(h, spot) && (drives || walks ? h.names.indexOf('*') >= 0 && called(h, p, false) : !!h.land && !/^(Town or place|Road or street|Airport)/.test(p.kind || ''));
  }
  // source: the layer tapped, or 'search' for a pin that Search set (props.kind: what Search calls it; props.box: the ground of a long trail)
  function showSavedNotice(el) {
    var old = el.querySelector('.saved-closures');
    if (old) old.remove();
    if (!savedNotice) return;
    var notice = document.createElement('p');
    notice.className = 'saved-closures';
    notice.textContent = savedNotice;
    var title = el.querySelector('h3');
    if (title) title.after(notice); else el.prepend(notice);
  }
  function show(el, at, props, source, fit) {
    var p = props || {}, search = source === 'search';
    var scope = window.PermitCells && window.PermitCells.point(at, p);
    if (/^CH/.test(p.src || '')) return;      // Ontario's rules are in js/ontario.js
    if (!/^(trails|mvum_roads|mvum_trails|roads_added|sites|search)$/.test(source) && !ground(source)) {      // no rule is about this but one for closed ground, and until the list is here nobody can say so
      var only = function (box) { showSavedNotice(el); var g = all().map(function (h) { return told(h, at, p, source); }).filter(Boolean); if (g.length) fill(box, g, at); else box.remove(); };
      if (!ready(scope)) { wait(el, LOSTLAND, only, fit, null, scope); return; }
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
      showSavedNotice(el);
      // A search name may be an alias. Keep the rules for the feature under the pin too.
      var found = all().map(function (h) { return actual && matches(h, at, tapped, actual, el._lines) ? h : told(h, at, p, source, search ? null : el._lines); }).filter(Boolean).map(function (h) {
        var s = h.tight && step([at.lng, at.lat], el._lines);
        return worded(h, function (way) { return s ? runs(s[0], s[1], way, s[2]) : nearest([at.lng, at.lat], way) < 160; }, el._props || p);
      });
      // Only a named road matched to the county line can replace the generic status.
      // A nearby track or a point without a line gets the conditional notice alone.
      if (el._roadStatus && el._lines && found.some(function (h) {
        return h.id === 'west-mojave-county-roads' && !h.where && h.roads.some(function (name) {
          return shares(el._props, name);
        });
      })) el._roadStatus.nodeValue = 'County road. Normal traffic only. No off-highway recreation.';
      if (found.length) fill(box, found, at); else box.remove();
      if (state) fillState(below, at);
      if (state && !B.borders) {
        borders();
        document.addEventListener('bcm:borders', function () { if (!el.isConnected) return; fillState(below, at); if (fit) fit(); }, { once: true });
      }
    }
    if (title && title.parentNode === el) title.after(box); else el.prepend(box);
    if (state) el.appendChild(below);
    if (ready(scope)) { tell(); return; }
    wait(el, state || drives ? LOSTRIDE : hike ? LOST : LOSTLAND, tell, fit, box, scope);
  }

  // Does a rule of the place itself tell a closure or closed hours on Forest Service ground at this spot? Then "not known here" is said of the other orders only (js/forest-orders.js).
  function closes(el, at) {
    var p = el._props || {}, source = el._source;
    return !!source && all().some(function (h) {
      return /National Forest|Forest Service/.test(h.by) && current(h).some(function (r) { return shut(r, h); }) &&
        (told(h, at, p, source) || el._search && matches(h, at, el._search, 'search'));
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
    var at = { lng: p[2], lat: p[3] }, props = { name: p[0], kind: p[1], area: area };
    if (!ready(window.PermitCells && window.PermitCells.point(at, props))) return null;
    var found = all().filter(function (h) { return matches(h, at, props, 'search'); });
    if (!found.length) return null;
    var id = found[0].id, rules = [];
    function result(text) {
      var canonical = found[0].names.length === 1 ? found[0].names[0] : '';
      return { id: id, text: text, canonical: canonical === '*' ? '' : B.bare(canonical) };
    }
    for (var i = 0; i < found.length; i++) {
      var active = current(found[i]);
      rules = rules.concat(active);
      var closed = active.find(function (r) { return shut(r, found[i]); });
      if (closed && closed[3]) return result(label(closed, found[i], at));
    }
    if (shortRules[id] && found.length === 1) return result(shortRules[id]);
    var order = ['Closed', 'Night', 'Permit', 'Season', 'Hours', 'Fee'];
    for (var n = 0; n < order.length; n++) {
      var r = rules.find(function (rule) { return rule[0] === order[n]; });
      if (!r) continue;
      var text = r[1];
      if (text.length <= 90) return result(text);
      if (r[0] === 'Closed') return result('Closure details on the card');
      return result(r[0] + ' details on the card');
    }
    return result('Read the local rules');
  }
  // walk: why the road is closed to vehicles, for a trip on foot (above)
  function goes(h, kind) { return kind === 'foot' || kind === 'bicycle' ? !h.ride || !!h.foot || !!h.bike && kind === 'bicycle' : !!h.ride || !!h.road; }

  // An alert for certain machines alone ("alertfor" names one with a motor): null for all others
  function only(h) { return (h.alertfor || []).some(function (k) { return !/^(foot|bicycle)$/.test(k); }) ? h.alertfor : null; }
  function grounded(h, lines) { return !!h.ground && lines.some(function (l) { return meets(h, l); }); }

  // A place in two squares is in the list twice: the same words are said once
  function once(l) { return l.filter(function (s, i) { return l.indexOf(s) === i; }); }

  B.permits = {
    summary: summary, closes: closes, link: link,
    lost: LOST, lostRide: LOSTRIDE, motor: motor, rides: rides, ready: ready, load: load, show: show,
    said: function (props, lines, source, day) {      // ground closed to everyone counts whatever the line is: the track is called CLOSED GROUND, and here is why
      return once(all(day).filter(function (h) { return grounded(h, lines) || about(h, motor(source, props)) && kinds(h, source) && listed(h, props) && (!called(h, props, false) ? !!h.wide && met([h], lines, 'foot').length > 0 : h.tight ? !barred(props) && met([h], lines).length > 0 : lines.some(function (l) { return meets(h, l) && !(h.shape && h.clear && !barred(props) && !strays(h.highways ? Object.assign({}, h, { clear: named(h) }) : h, l)); })); }).map(function (h) {
        return (grounded(h, lines) ? h.by + '. ' : '') + sentence(worded(h, function (way) { return met([Object.assign({}, h, { way: way })], lines).length > 0; }, props), day && planned(h, day));
      }));
    },
    state: function (props, lines, source) { return hikes && rides(source, props) ? ruled(lines) : []; },
    alerts: function () { return (hikes || []).filter(function (h) { return alert(h); }).map(function (h) { return { id: h.id, only: only(h), say: alert(h, null, true), boxes: boxes(h), marks: (h.marks || []).filter(function (m) { return !/^(over|off|later)$/.test(stage(m[3], m[4], today(h))); }), along: !!h.along }; }); },
    // On foot or by bicycle: only the alerts that are meant for them too ("alertfor")
    tripAlerts: function (lines, kind, day, runs) {
      var out = [];
      trod((hikes || []).filter(function (h) { return h.alert && (only(h) || /^(foot|bicycle)$/.test(kind) ? (h.alertfor || []).indexOf(kind) >= 0 : true); }).map(function (h) { return h.alertway ? Object.assign({}, h, { way: h.alertway }) : h; }), lines, kind, runs).forEach(function (h) {
        var a = alert(h, day && day > today(h)[0] ? day : undefined);      // only what holds on the day of the trip
        if (a && out.indexOf(a) < 0) out.push(a);
      });
      return out;
    },
    // For a trip that is followed: closures in force that day whose roads the planner does not know (a "shut" of words only), and that have no alert for this way to travel
    closedOn: function (lines, kind, day) {
      return trod((hikes || []).filter(function (h) { return !h.ebike && !Array.isArray(h.shut) && goes(h, kind) && !(h.alert && (!/^(foot|bicycle)$/.test(kind) || (h.alertfor || []).indexOf(kind) >= 0)) && h.rules.some(function (r) { return r[0] === 'Closed' && /^(now)?$/.test(stage(r[2], r[3], day, r[4])); }); }), lines, kind).map(function (h) { return h.by; });
    },
    // Do these lines touch ground closed to everyone? Then a file says it at the start of the track's name
    // ('CLOSED GROUND: '), on the day of the trip (day) or today: not for a closure that has not begun, is over or not in its season.
    closedGround: function (lines, day) { return (hikes || []).some(function (h) { var on = day && day > today(h)[0] ? day : today(h); return grounded(h, lines) && h.rules.some(function (r) { return r[0] === 'Closed' && /^(now)?$/.test(stage(r[2], r[3], on, r[4])); }); }); },      // a day gone by counts as today, as in planned()
    // Why the track is called that, when and by whom: for a track that no other words come with
    grounds: function (lines, day) { return all(day).filter(function (h) { return grounded(h, lines); }).map(function (h) { return h.by + '. ' + sentence(h, day && planned(h, day)); }); },
    // A trip has no trail names to go by, only its way: every rule whose ground it touches is said. With a motor, those about riding and about
    // the road; by bicycle or on foot, those about hiking, and of the riding places those that ask it of everyone.
    trip: function (lines, kind, day, runs) {
      function asks(h) {      // a road closed to vehicles for damage or danger, and nothing said about walkers: they are told to ask, not that it is closed to them
        return kind === 'foot' && !!h.walk && !goes(h, kind) && h.rules.some(function (r) { return r[0] === 'Closed' && /^(now)?$/.test(stage(r[2], r[3], day && day > today(h)[0] ? day : today(h), r[4])); });
      }
      return once(trod(all(day).filter(function (h) { return !h.ebike && (goes(h, kind) || asks(h)); }), lines, kind, runs).map(function (h) {
        return 'On or close to this trip, ' + h.by + '. ' + sentence(h, goes(h, kind) ? planned(h, day) : [['Check first', 'Closed to vehicles because of ' + h.walk + '. The page does not say whether you may walk there: ask first.']]);
      }))
        .concat(hikes && /^(atv|utv|motorcycle)$/.test(kind) ? ruled(lines) : []);
    }
  };
})();
