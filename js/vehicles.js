/* Trailcheat: which vehicles a Forest Service motor route lists, from the classes of its record (tools/fetch_mvum.py, classes()), what a limit in the
   words of a BLM or state record means for one vehicle on one day, and what a road's own name says. The one place for each of these: the popup and the saved files (js/map.js, js/files.js), "What are you driving?" (js/ride.js) and the trip planner
   (js/plan-worker.js, a worker without a page: so nothing here may touch window or document).
   A jeep is not a passenger car: the record has a class of its own for "sport utility vehicles, light trucks", high clearance ("jeep").
   Where only "four wheel drive over 50 inches" is listed ("wide"), the record does not say if a width limit keeps a full-size jeep or a wide
   UTV out, also where the rule says "open to all vehicles". That, and a class the rule allows but the record gives no dates for, is unknown: never "not allowed", never "open". */
var VEHICLES = (function () {
  'use strict';
  var YEAR = '01/01-12/31', NO = 'not allowed', UNKNOWN = 'unknown, the record gives no dates';
  var LIMIT = /State record: (?!motor vehicles allowed)/;
  var SOMETIME = 'part of the year, dates not in the record', CLASSES = ['car', 'jeep', 'wide', 'atv', 'motorcycle'];
  var WIDTH50 = ['7', '8', '16', '17'];       // the MVUM's route types for vehicles 50 inches wide or less
  // The same zone pairs serve forest orders and the vehicle records.
  // Use both sides of a boundary when a square covers more than one zone.
  var east = 'America/New_York', central = 'America/Chicago', mountain = 'America/Denver', west = 'America/Los_Angeles';
  function zones(p) {
    if (p.at) {
      var x = p.at[0], y = p.at[1], state = p.state;
      if (state === 'CH') return ['Europe/Zurich'];
      if (state === 'ON') return ['America/Toronto', 'America/Winnipeg'];
      if (state === 'AZ') return ['America/Phoenix', mountain];
      if (state === 'ID') return y < 45.5 ? [mountain] : y > 46.5 ? [west] : [mountain, west];
      if (state === 'OR') return x < -118 ? [west] : [mountain, west];
      if (state === 'NV') return x < -115 ? [west] : [west, mountain];
      if (/^(CA|WA)$/.test(state)) return [west];
      if (/^(CO|MT|NM|UT|WY)$/.test(state)) return [mountain];
      if (/^(AR|IA|IL|LA|MN|MO|MS|OK|WI)$/.test(state)) return [central];
      if (/^(CT|DC|DE|GA|MA|MD|ME|NC|NH|NJ|NY|OH|PA|RI|SC|VA|VT|WV)$/.test(state)) return [east];
      if (/^(KS|ND|NE|SD|TX)$/.test(state)) return [central, mountain];
      if (/^(FL|IN|KY|MI|TN)$/.test(state)) return [east, central];
      if (x < -119) return [west];
      if (x < -112) return [mountain, west];
      if (x < -103) return [mountain];
      if (x < -98) return [central, mountain];
      if (x < -88) return [central];
      return x < -82 ? [east, central] : [east];
    }
    var n = p.forestname || '';
    if (p.unitid === '06') return [/Malheur|Wallowa/.test(n) ? 'America/Denver' : 'America/Los_Angeles', 'America/Los_Angeles'];      // Oregon and Washington; those two reach Mountain time
    return /Humboldt|Toiyabe/.test(n) ? ['America/Los_Angeles', 'America/Los_Angeles']
      : /Ashley|Boise|Bridger|Teton|Caribou|Targhee|Dixie|Fishlake|Manti|Payette|Salmon|Challis|Sawtooth|Uinta|Wasatch/.test(n) ? ['America/Denver', 'America/Denver'] : ['America/Denver', 'America/Los_Angeles'];
  }
  var clocks = {};
  function days(selected, points, B) {
    if (selected) return [selected];
    var now = new Date(), found = new Set();
    function inZone(zone) {
      if (B && B.closures) return B.closures.kit.today(zone);
      var parts = {};
      if (!clocks[zone]) clocks[zone] = new Intl.DateTimeFormat('en-US', { timeZone: zone, year: 'numeric', month: '2-digit', day: '2-digit' });
      clocks[zone].formatToParts(now).forEach(function (p) { parts[p.type] = p.value; });
      return parts.year + '-' + parts.month + '-' + parts.day;
    }
    function add(zone) { found.add(zone); }
    (points || []).forEach(function (at) {
      var states = B && B.statesAt ? B.statesAt(at) : [];
      if (!states.length && B && B.regionAt) {
        var region = B.regionAt({ lng: at[0], lat: at[1] });
        if (region && region.id !== 'US') states = [{ code: region.id }];
      }
      if (!states.length) states = [{}];
      states.forEach(function (state) { zones({ at: at, state: state.code }).forEach(add); });
    });
    if (!found.size) [east, west].forEach(add);
    return Array.from(new Set(Array.from(found, inZone))).sort();
  }
  // A tab can stay open across midnight. Recheck on the minute and on return.
  function watchDay(check) {
    function next() {
      setTimeout(function () { next(); check(); }, 60000 - Date.now() % 60000);
    }
    next();
    document.addEventListener('visibilitychange', check);
  }
  function number(day) { return +day.slice(5).replace('-', ''); }
  function dates(d) { return d === YEAR ? 'all year' : d ? d.replace(/-/g, ' to ').replace(/,/g, ' and ') : NO; }

  // Done once for each route. Afterwards: car, jeep, atv, motorcycle hold the days it is listed for them; ask_car (a jeep), ask_utv, ask_atv and
  // ask_motorcycle the days it may be open, but the record does not settle it. A UTV over 50 inches goes where ATVs go, except on 50 inch routes.
  function settle(p) {
    var s = String(p.symbol), narrow = WIDTH50.indexOf(s) >= 0, single = s === '9' || s === '10', street = s === '3' || s === '4', every = /^[1256]$/.test(s);
    // A few records contradict themselves ("open to motorcycles" with dates for ATVs too): the stricter half is shown, and the popup says so.
    (single ? ['car', 'jeep', 'wide', 'atv'] : narrow ? ['car', 'jeep', 'wide'] : street ? ['atv', 'motorcycle'] : []).forEach(function (k) {
      if (p[k]) { delete p[k]; p.unsure = true; }
    });
    if (shutName(p.name)) {                  // "CLOSED ROAD" in the Forest Service's own record: closed, whatever dates it still carries
      CLASSES.concat('undated').forEach(function (k) { delete p[k]; });
      p.nameshut = true;
      return p;
    }
    var lost = ' ' + (p.undated || '') + ' ', named = function (k) { return lost.indexOf(' ' + k + ' ') >= 0; };
    // high: sedans have dates, the jeep's own class has none. Not listed is not open: unsettled, for the days a sedan may go.
    if (!p.jeep) p.jeep = named('high') ? '' : p.car || '';
    // A road that is open for a season by its rule and to jeeps, but "all year" to sedans (the Eldorado forest): the season holds for both.
    if (/^(2|4|6|12)$/.test(s) && p.car === YEAR && p.jeep && p.jeep !== YEAR) { p.car = p.jeep; p.unsure = true; }
    // Idaho Parks lists less than the Forest Service ("differ", tools/idaho_parks.py; "parks" in a planner record): there a blank is a "no", the stricter of the two
    if (p.differ || named('parks')) every = single = street = false;
    var lets = narrow && !p.differ && !named('parks');       // a 50 inch route lets ATVs and motorcycles in
    // "Seasonal" in the rule and no season in the dates (about 500 records): never "all year". Every class the rule lets in, or the record names, may be
    // open on any day, and none is listed for sure.
    if ((/^(2|4|6|8|10|12|17)$/.test(s) || /Seasonal/.test(p.rule || '')) && !CLASSES.some(function (k) { return p[k] && p[k] !== YEAR; })) {
      p.seasonal = p.nodates = true;
      if (!narrow && (every || street || p.jeep || p.car || p.wide || named('car'))) p.ask_car = YEAR;
      if (every || lets || p.atv || named('atv')) p.ask_atv = YEAR;
      if (!narrow && (p.ask_atv || p.wide)) p.ask_utv = YEAR;
      if (every || lets || single || p.motorcycle || named('motorcycle')) p.ask_motorcycle = YEAR;
      CLASSES.forEach(function (k) { delete p[k]; });
      return p;
    }
    // No dates for this class: those of the others where they all agree, else all year
    var known = [p.car, p.jeep, p.wide, p.atv, p.motorcycle].filter(Boolean), any = known.length && known.every(function (d) { return d === known[0]; }) ? known[0] : YEAR;
    function ask(k, yes) { if (yes) p[k] = yes; else delete p[k]; }
    ask('ask_car', !p.jeep && !narrow && !single && (p.car || p.wide || ((every || street || named('car')) && any)));
    ask('ask_atv', !p.atv && !single && !street && (every || lets || named('atv')) && any);
    ask('ask_utv', !p.atv && !narrow && !street && (p.wide || p.ask_atv));
    ask('ask_motorcycle', !p.motorcycle && !street && (every || lets || single || named('motorcycle')) && any);
    return p;
  }

  // Idaho Parks' own words on a line (state, said) that shut out a vehicle, also where BLM or the Forest Service lists it: p.bars, letters of c (cars), m, a, u.
  // Its "no" beats a listed "yes": dashed, never green. For every kind of line, once, before settle(). bars() in tools/build_routes.py reads the words the
  // same way for the planner: change both.
  function barred(p) {
    var out = '', said = p.said || '', dated = CLASSES.some(function (k) { return p[k] && p[k] !== YEAR; }) || /\b(closed|open) \w+ \d/i.test(p.note || '');
    // BLM lists it and Idaho Parks adds a limit of its own, such as a season: also not certain, for every vehicle and on every day (the safe side)
    if (LIMIT.test(p.note || '') && !p.by && (p.motor && p.use || p.open)) out = 'cmau';
    if (!p.state && !said && !out) return p;
    String(p.state || '').split(' / ').forEach(function (s) {
      out += /^(Not for motor|Foot and horse)/i.test(s) || (/part of the year/i.test(s) && !dated) ? 'cmau' : /^Highway-legal/i.test(s) ? 'mau' : /^Motorcycles only/i.test(s) ? 'cau' : /^Vehicles 50/i.test(s) ? 'cu' : /^Wide trail/i.test(s) ? 'c' : '';
    });
    if (/\bOHV use (is )?prohibited/i.test(said)) out += 'mau';
    if (/\bclosed\b|\bclosure\b|authorized[- ]use[- ]only|(non-?motorized|pedestrian)[- ](access |public )?only/i.test(said) || (/motorized (& mechanized )?use (is )?prohibited/i.test(said) && !dated)) out += 'cmau';
    out = 'cmau'.split('').filter(function (k) { return out.indexOf(k) >= 0; }).join('');
    if (out) p.bars = out;
    return p;
  }
  // The vehicles of p.bars that the land's own agency does list: only there do the two records disagree. s: the layer; for a Forest Service route after settle().
  function doubted(s, p) {
    var b = p.bars || '', lets = s === 'roads_added' ? (p.open ? 'cmau' : '') : s === 'trails' ? (p.motor && !p.by && !/State record: motor vehicles allowed/.test(p.note || '') ? { 'Motorcycle single track': 'm', 'ATV trail': 'ma', 'UTV trail': 'mau', 'All vehicles': 'cmau' }[p.use] || '' : '')
      : (p.jeep || p.car ? 'c' : '') + (p.motorcycle ? 'm' : '') + (p.atv ? 'au' : '');
    if (s.indexOf('mvum') === 0 && WIDTH50.indexOf(String(p.symbol)) >= 0) lets = lets.replace('u', '');      // a 50 inch route is closed to a UTV over 50 inches: nothing to doubt
    return lets.split('').filter(function (k) { return b.indexOf(k) >= 0; }).join('');
  }

  // ---- A limit in a record's own words ("note"), for one vehicle on one day. The one reading of it: for the popup, the saved files, "What are you driving?" and the planner.
  var USES = { motorcycle: ['Motorcycle single track', 'ATV trail', 'UTV trail', 'All vehicles'], atv: ['ATV trail', 'UTV trail', 'All vehicles'], utv: ['UTV trail', 'All vehicles'], car: ['All vehicles'] };      // the kinds of BLM trail each may use
  var ASK = 'People ride here, but BLM has no decision on record yet. Check with the field office';      // tools/blm_public.py writes it
  var MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
  var DAY = '(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\\.? ?(\\d{1,2})(?:st|nd|rd|th)?|(\\d{1,2})/(\\d{1,2}))(?![\\d/])', SPAN = DAY + ' ?(?:-|to|through) ?(?:sunrise )?' + DAY;
  var HOURS = '( between \\d+ ?[ap]\\.?m\\.? and \\d+ ?[ap]\\.?m\\b\\.?| \\d+(?::\\d+)? ?[ap]\\.?m\\b\\.?(?: - \\d+(?::\\d+)? ?[ap]\\.?m\\b\\.?)?)?';
  var WIDE = /only vehicles (\d+) inches wide or less|\bopen to (\d+) ?in(?:ch(?:es)?)? wide vehicles|(?:\blimited (?:by|to) )?\b(\d\d) ?(?:inches|in\b\.?|") ?(?:wide )?or less/gi;
  // No motor vehicle at all, on any day
  var NEVER = new RegExp(['impassable', 'closed to (?:public )?motor vehicles', 'not for motor vehicles', 'foot and horse only', 'not open to public driving', 'not driveable', '\\badmin(?:istrative)? use only', 'management use only',
    'limited to authorized\\/permitted user', '\\bno vehicles\\b', 'non-mechanized', 'e-bikes allowed with shared non-motorized use', 'state parks list it for (?:hikers|bicycles|horses)', 'closed by its travel plan', 'game retrieval only', 'hunter access in season only', 'tracked over-snow vehicles only', 'mountain bike trail', '\\blist(?:s it)?(?:, [^:]*)?: (?:for hikers|for horses|closed)', '^closed\\.?$'].join('|'), 'i');
  // Words that name the machines a route is for: who may, the rest may not
  var ONLY = [[/\bATVs and motorcycles only, no cars/gi, 'atv motorcycle utv?'], [/single track, limited to motorcycles, e-bikes, bikes,? and shared non-motorized/gi, 'motorcycle'], [/\bmotorcycles only/gi, 'motorcycle'], [/\bATVs only/gi, 'atv'],
    [/motorized limited to UTV or smaller(?: and shared non-motorized)?|motorized limited to UTV\/ATV, motorc[a-z]* and e-bike,? and shared non-motorized/gi, 'utv atv motorcycle'], [/motorized limited to ATV or smaller(?: and shared non-motorized)?/gi, 'atv motorcycle'],
    [/\bopen to motorcycles(?= from)/gi, 'motorcycle'], [/, open to shared non-motorized year round/gi, 'car utv atv motorcycle'], [/street-legal vehicles only(?:, no ATVs or UTVs)?/gi, 'car'],      // a dirt bike as sold has no plate
    [/closed to off-highway riding; only designated county roads and highways are open/gi, 'car?']];
  function bare(note) { return String(note || '').replace(/^OpenStreetMap: |\b(BLM|State record|Park rule): /g, '').split(ASK).join(''); }
  function every() { var out = []; for (var m = 1; m <= 12; m++) for (var i = 1; i <= new Date(2024, m, 0).getDate(); i++) out.push(m * 100 + i); return out; }
  var YEARDAYS = every(), read = {};
  // What may stand before and after "closed" as part of the closing words. Anything else stays in the note, as a limit nobody has read ("Permit required, closed January 1 - April 30").
  var LEAD = /^ *(?:(?:the )?(?:route|road|trail|area) (?:is )?|limited by route |(?:subject to|limited by) (?:the )?[\w' -]*?(?:human entry |winter )+)?$/i;
  var AFTER = /^ ?(?:to all(?: motorized| public)?(?: use| travel| access)?|to (?:the )?public|(?:motorized )?(?:use|travel|access)|for (?:the )?(?:winter|season))? ?(?:from|between)? ?$/i;
  // The days a note closes, and the note without the words that say so. hour: closed for a part of the day only, which counts as closed: better left out than wrong
  function spans(note) {
    if (Object.prototype.hasOwnProperty.call(read, note)) return read[note];
    var out = { shut: {}, hour: {}, any: false, rest: '' };
    function take(m, hour, open) {
      var n = function (i) { return m[i] ? (MONTHS.indexOf(m[i].toLowerCase()) + 1) * 100 + +m[i + 1] : +m[i + 2] * 100 + +m[i + 3]; }, a = n(0), b = n(4);
      out.any = true;
      YEARDAYS.forEach(function (d) {
        var inside = a <= b ? d >= a && d <= b : d >= a || d <= b;
        if (inside === !open) { if (hour) out.hour[d] = 1; else out.shut[d] = 1; }
      });
    }
    out.rest = bare(note).replace(new RegExp('([^.;,]*?)(?:\\bclos(?:ed|ure)\\b|\\bno motorized\\/mechanized\\b)([^.;]*?)' + SPAN + HOURS + '(?: due to [^.;]*closures)?', 'gi'), function () {
      take([].slice.call(arguments, 3, 11), arguments[11], false);
      return (LEAD.test(arguments[1]) ? '' : arguments[1]) + (AFTER.test(arguments[2]) ? '' : arguments[2]);
    }).replace(new RegExp('((?:^|[.;]) *)(?:open|lists a season),?(?: from)? ' + SPAN, 'gi'), function () {
      take([].slice.call(arguments, 2, 10), '', true);
      return arguments[1];
    }).replace(new RegExp('^( *) from ' + SPAN, 'i'), function () {        // "Open to motorcycles from 4/11-9/19", once the machine is read
      take([].slice.call(arguments, 2, 10), '', true);
      return '';
    });
    return (read[note] = out);
  }
  // 'never' (no motor vehicle on any day), 'closed' (that day), 'not' (another machine's, or too narrow), 'unclear' (there is a limit these lines cannot read), 'width' (a UTV over 50 in: it may
  // or may not fit) or ''. A limit nobody can read is not a closure and no permission: the popup says "listed, with a limit", the ride view draws it dashed, the planner goes there last.
  // d can be several days (two dates at once, near a time zone or in a wide view): the strictest answer holds.
  function limit(note, d, kind) {
    if (!note) return '';
    if (Array.isArray(d)) { var all = d.map(function (n) { return limit(note, n, kind); }); return ['never', 'closed', 'not', 'unclear', 'width'].filter(function (w) { return all.indexOf(w) >= 0; })[0] || ''; }
    var not = false, unclear = false, tight = false, text = bare(note), room = { motorcycle: 0, atv: 50, utv: 51 }[kind];
    if (NEVER.test(text.trim())) return 'never';
    text = text.replace(WIDE, function (all, a, b, c) {
      var inches = +(a || b || c);
      if (inches < (room === undefined ? 999 : room)) not = true;        // no car is known to fit
      else if (kind === 'utv') tight = true;
      return '';
    });
    ONLY.forEach(function (o) {
      text = text.replace(o[0], function () {
        var who = o[1].split(' ');
        if (who.indexOf(kind + '?') >= 0) unclear = true; else if (who.indexOf(kind) < 0) not = true;
        return '';
      });
    });
    var when = spans(text), rest = when.rest.replace(/motor vehicles allowed, kinds not listed|no bicycles|\d+(:\d+)? ?[ap]\.?m\b\.?/gi, '');
    return not ? 'not' : when.shut[d] || when.hour[d] ? 'closed' : unclear || /[a-z0-9]/i.test(rest) ? 'unclear' : tight ? 'width' : '';
  }
  // The days a note leaves open, when the day d is not one of them ("Closed December 1 - April 15": "04/16-11/30"); null when it is, or without dates
  function openRest(note, d) {
    var when = spans(bare(note).replace(WIDE, '').replace(/\bopen to motorcycles(?= from)|, open to shared non-motorized year round/gi, '')), out = [], two = function (n) { return (n < 10 ? '0' : '') + n; };
    if (!when.shut[d] && !when.hour[d]) return null;
    YEARDAYS.forEach(function (n, k) {
      var p = YEARDAYS[k - 1];
      if (when.shut[n] || when.hour[n]) return;
      if (!k || when.shut[p] || when.hour[p]) out.push([n, n]);
      out[out.length - 1][1] = n;
    });
    if (out.length > 1 && out[0][0] === 101 && out[out.length - 1][1] === 1231) out[0][0] = out.pop()[0];      // over New Year: one season
    return { part: !when.shut[d], days: out.filter(function (r) { return r[0] !== 229 || r[1] !== 229; }).map(function (r) { return [r[0] === 229 ? 301 : r[0], r[1] === 229 ? 228 : r[1]].map(function (n) { return two(Math.floor(n / 100)) + '/' + two(n % 100); }).join('-'); }).join(',') };
  }
  function closedText(note, d, when) {       // '' or "closed today, listed 04/16 to 11/30". when: "today", "on Dec 27, 2026"
    var rest = openRest(note, d);
    return !rest ? '' : (rest.part ? 'closed at some hours ' : 'closed ') + when + (rest.days ? (rest.part ? ', listed at all hours ' : ', listed ') + dates(rest.days) : '');
  }

  // ---- What a road's or trail's own name says. roads.closed_name() in tools/roads.py decides the same when a square is built ("shut"), with a few forms less; a Forest Service route with dates of its own goes by its record.
  var PARTLY = /\bclosed (to (?!all\b|(the )?public|every)|(in |for |during )?(the )?(winter|season|mud|spring)|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d\d?[\/-]))/i;
  function shutName(name) {                  // closed or abandoned, for everybody
    name = String(name || '').trim();
    return /[([][^)\]]*\b(closed|abandoned)\b|^(closed|abandoned|temporarily closed)( roads?| rd| old road| runway| atv link|( jeep)? trail)?\b[\s()\d*.]*(\(.*)?$|\bclosed road$|- *(closed|abandoned)( section)?$|^abandoned\b(?! (rail\w*|beaver|mines?|mining|logging|tram\w*|town|homestead|quarry|canal)\b)|^closed *-|\bclosed( indefinitely| permanently| \d{4}| at [^,;]* for (restoration|repairs?))?$|\b(decommissioned|discontinued)\b/i.test(name) &&
      !(PARTLY.test(name) && !/\babandoned\b/i.test(name));
  }
  function named(name, kind, d) {            // is it closed to this vehicle that day, by its name? kind: a machine or 'bicycle'
    name = String(name || '');
    if (Array.isArray(d)) return d.some(function (n) { return named(name, kind, n); });
    if (!/\b(closed|abandoned|decommissioned|discontinued)\b/i.test(name)) return false;
    var motor = kind !== 'bicycle', atv = /\bclosed to (atv|utv)/i.test(name);
    return shutName(name) || (/\bclosed (in |for |during )?(the )?winter/i.test(name) && (d >= 1201 || d <= 331)) || (motor && /\bclosed to (motor|vehic|traffic)/i.test(name)) || (kind === 'car' && /\bclosed to cars\b/i.test(name)) ||
      (motor && kind !== 'car' && /\bclosed to ohv/i.test(name)) || (atv && (kind === 'utv' || (kind === 'atv' && /\bclosed to [^)]*\batv/i.test(name))));
  }
  var SHUT_WORDS = 'Its name says closed or abandoned. Do not count on it: ask the land manager.';
  function nameSays(name) {                  // the words for the popup, or ''
    return shutName(name) ? SHUT_WORDS : /\bclosed (in |for |during )?(the )?winter/i.test(name || '') ? 'Its name says closed in winter. No dates are on record: this map counts December to March.' :
      /\bclosed to (motor|vehic|traffic|cars\b|ohv|atv|utv)/i.test(name || '') ? 'Its name says ' + /\bclosed to [^)\]]*/i.exec(name)[0].toLowerCase().replace(/\b(atv|utv|ohv)/g, function (w) { return w.toUpperCase(); }) + '.' : '';
  }
  // No bicycles, on a line of the map or in a record of the planner: foot and horse only by Idaho Parks, or a closure "to all use", to "human entry" or to
  // "motorized/mechanized" use, on its days
  // A bicycle is kept off by "closed to all use", "human entry", "motorized/mechanized" (mechanized means bicycles), "no bicycles" or "impassable"; "motorized" alone never is about bicycles.
  function noBikes(p, d) {
    if (Array.isArray(d)) return d.some(function (n) { return noBikes(p, n); });
    return /no bicycles|foot and horse only|\bimpassable\b/i.test((p.state || '') + ' ' + (p.note || '')) || (/\bclos(ed|ure) to all use\b|human entry|no motorized\/mechanized/i.test(p.note || '') &&
      p.note.split(/[.;]+ +(?=[A-Z])/).some(function (part) {
        var when = /\bclos(ed|ure) to all use\b|human entry|no motorized\/mechanized/i.test(part) && spans(part);
        return when && (!when.any || !!when.shut[d] || !!when.hour[d]);
      }));
  }
  // Badin Lake's order closes its OHV trails to bicycles too, December 15 through March 31 (layers/permits.json, "badin-lake-ohv"; tools/check_vehicles.js compares the two)
  var BADIN = { park: 'badin', from: 1215, to: 331 };
  function parkShut(park, kind, d) { return park === BADIN.park && kind === 'bicycle' && [].concat(d).some(function (n) { return n >= BADIN.from || n <= BADIN.to; }); }

  var LETTER = { car: 'c', motorcycle: 'm', atv: 'a', utv: 'u' }, UNSURE = 'uncertain, the records differ: ask first';
  // The popup's rows for a BLM or state motor trail with its kind ("use"): [picture, who, what]. yes: what stands for "listed"; when: "today"
  function trail(p, d, when, given) {
    var note = p.note || '', use = p.use || '', street = /street-legal vehicles only/i.test(note), most = 0;
    if (p.shut || shutName(p.name)) return [];                    // its Status says so
    if (given === 'listed' && /State record: motor vehicles allowed/.test(note)) given = 'only in the state’s record';      // dashed in the ride view, never green
    bare(note).replace(WIDE, function (all, a, b, c) { most = Math.min(most || 999, +(a || b || c)); return ''; });
    function differs(kind) { return given === 'listed' && (p.bars || '').indexOf(LETTER[kind]) >= 0; }      // Idaho Parks shuts it out: dashed in the ride view
    function says(kind) {
      var v = limit(note, d, kind), may = USES[kind].indexOf(use) >= 0;
      if (use === 'Not for motor vehicles') return 'not listed';
      if (v === 'never') return 'closed: read the limit below';
      if (named(p.name, kind, d)) return 'closed ' + when + ', by its name';
      if (kind === 'motorcycle' && street && (may || !use)) return closedText(note, d, when) || (differs(kind) ? UNSURE : given === 'listed' ? 'listed if street legal' : given);
      if (kind === 'utv' && most && most <= 50 && use !== 'Motorcycle single track' && !/motorcycles only/i.test(note)) return 'only ' + most + ' inches wide or less';
      var ask = kind === 'utv' && use === 'ATV trail';                 // no width on record: BLM has a class of its own for UTVs
      var yes = differs(kind) ? UNSURE : given;
      if (v === 'not' || !may && !ask) return 'not listed';
      return v === 'closed' ? closedText(note, d, when) : ask ? 'not listed, ask about width' : yes + (v === 'unclear' ? ', with a limit: read it below' : v === 'width' ? ', only ' + most + ' inches wide or less' : '');
    }
    return (use === 'All vehicles' ? [['jeep', 'Jeeps, cars and trucks', says('car')]] : []).concat([['utv', 'UTVs', says('utv')], ['atv', 'ATVs', says('atv')], ['moto', 'Motorcycles', says('motorcycle')]]);
  }

  // A Forest Service route whose name closes it on a day that its record lists ("Loop (Closed in Winter)", all year): the two disagree. Never green, never hidden: dashed, used last, and said.
  var DATES = { car: ['jeep', 'car'], utv: ['atv'], atv: ['atv'], motorcycle: ['motorcycle'] };
  function inDates(v, d) {
    return String(v || '').split(',').some(function (r) {
      var a = +r.slice(0, 2) * 100 + +r.slice(3, 5), b = +r.slice(6, 8) * 100 + +r.slice(9, 11);
      return r.length === 11 && (a <= b ? d >= a && d <= b : d >= a || d <= b);
    });
  }
  function clash(p, kind, v) {               // v: the dates to look at
    return !!v && !!p.name && !p.nameshut && !(kind === 'utv' && WIDTH50.indexOf(String(p.symbol)) >= 0) && /\bclosed\b/i.test(p.name) && YEARDAYS.some(function (d) { return inDates(v, d) && named(p.name, kind, d); });
  }
  function called(name) { return /\bclosed (in |for |during )?(the )?winter/i.test(name) ? 'closed in winter' : (/\bclosed to [^)\]]*/i.exec(name) || ['closed'])[0].toLowerCase().replace(/\b(atv|utv|ohv)/g, function (w) { return w.toUpperCase(); }); }
  function nameDiffers(p) {                  // the sentence for the popup and the saved file, or ''
    var said = [];
    Object.keys(DATES).forEach(function (kind) { DATES[kind].forEach(function (k) { if (clash(p, kind, p[k]) && said.indexOf(p[k]) < 0) said.push(p[k]); }); });
    return said.length ? 'Its name says ' + called(p.name) + '; the record says ' + said.map(dates).join(' or ') + ': ask the ranger district.' : '';
  }
  // The lines of the popup, after settle(): [picture, who, what]. A line that lists a vehicle says so too when the name or Idaho Parks' record disagrees.
  function words(p) {
    var doubts = doubted('mvum', p);
    return rowsOf(p).map(function (r) {
      var kind = { jeep: 'car', utv: 'utv', atv: 'atv', moto: 'motorcycle' }[r[0]], v = r[1] === 'Passenger cars' ? p.car : kind === 'car' ? p.jeep : p[DATES[kind][0]];
      if (!v || p.nameshut || p.nodates || !/^(all year|\d\d\/)/.test(r[2])) return r;
      return [r[0], r[1], r[2] + (clash(p, kind, v) ? ', but its name says ' + called(p.name) : '') + (doubts.indexOf(LETTER[kind]) >= 0 ? ', but the records differ: ask first' : '')];
    });
  }
  function rowsOf(p) {
    if (p.nameshut) return [['jeep', 'Jeeps, cars and trucks'], ['utv', 'UTVs'], ['atv', 'ATVs'], ['moto', 'Motorcycles']].map(function (r) { return r.concat('closed, by its name'); });
    if (p.nodates) return [['jeep', 'Jeeps, cars and trucks', 'car'], ['utv', 'UTVs', 'utv'], ['atv', 'ATVs', 'atv'], ['moto', 'Motorcycles', 'motorcycle']].map(function (r) {
      var tight = r[2] !== 'utv' ? '' : WIDTH50.indexOf(String(p.symbol)) >= 0 ? ', only 50 inches wide or less' : / 62 inches/.test(p.rule || '') ? ', only 62 inches wide or less' : '';
      return [r[0], r[1], p['ask_' + (tight ? 'atv' : r[2])] ? SOMETIME + tight : p.ask_car || p.ask_atv || p.ask_motorcycle ? NO : 'not named in the record'];
    });
    // A blank, and the days the others have where they all agree: outside them the filter hides it and the planner keeps off
    function blank(k, what) { return (what || (/Seasonal/.test(p.rule || '') ? SOMETIME : UNKNOWN)) + (p['ask_' + k] !== YEAR ? '. For others: ' + dates(p['ask_' + k]) : ''); }
    var out = [], narrow = WIDTH50.indexOf(String(p.symbol)) >= 0, limit = / 62 inches/.test(p.rule || '') ? ', only 62 inches wide or less' : '';
    var wide = p.wide && dates(p.wide) + ' for 4x4s over 50 inches wide. The record does not say if a width limit applies: check the printed map';
    var low = /Seasonal/.test(p.rule || '') ? SOMETIME : UNKNOWN;
    if (p.jeep && p.jeep === p.car) out.push(['jeep', 'Jeeps, cars and trucks', dates(p.car)]);
    else if (p.jeep) {
      out.push(['jeep', 'Jeeps, SUVs and pickups', dates(p.jeep)]);
      out.push(['jeep', 'Passenger cars', p.car ? dates(p.car) : /^[1-6]$/.test(String(p.symbol)) ? low : NO]);
    } else if (p.ask_car && p.wide && !p.car) {
      out.push(['jeep', 'Jeeps and other 4x4s', wide]);
      out.push(['jeep', 'Passenger cars', /^[1-6]$/.test(String(p.symbol)) ? low : NO]);
    } else if (p.ask_car && p.car) {
      out.push(['jeep', 'Jeeps, SUVs and pickups', blank('car', 'unknown, the record lists passenger cars only')]);
      out.push(['jeep', 'Passenger cars', dates(p.car)]);
    } else out.push(['jeep', 'Jeeps, cars and trucks', p.ask_car ? blank('car') : NO]);
    // The records have no word for UTVs. The owner's rule: a 50 inch limit holds for them too; with no width given they go where ATVs go.
    out.push(['utv', 'UTVs', narrow && (p.atv || p.ask_atv) ? (p.atv && p.atv !== YEAR ? dates(p.atv) + ', ' : '') + 'only 50 inches wide or less' :
      p.atv ? dates(p.atv) + limit : p.ask_utv ? (p.wide ? wide : blank('utv')) : NO]);
    out.push(['atv', 'ATVs', p.atv ? dates(p.atv) : p.ask_atv ? blank('atv') : NO]);
    out.push(['moto', 'Motorcycles', p.motorcycle ? dates(p.motorcycle) : p.ask_motorcycle ? blank('motorcycle') : NO]);
    return out;
  }
  return { zones: zones, days: days, number: number, watchDay: watchDay, width50: WIDTH50, dates: dates, settle: settle, words: words, barred: barred, doubted: doubted,
    uses: USES, ask: ASK, limit: limit, closedText: closedText, shutName: shutName, named: named, nameSays: nameSays, nameDiffers: nameDiffers, nameShut: SHUT_WORDS, noBikes: noBikes, parkShut: parkShut, badin: BADIN, trail: trail };
})();
if (typeof module !== 'undefined') module.exports = VEHICLES;        // for tests with node
