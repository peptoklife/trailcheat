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
  function settle(p) { return state(classes(p)); }
  function classes(p) {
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
      if (!narrow && !single && (every || street || p.jeep || p.car || p.wide || named('car'))) p.ask_car = YEAR;
      if (!single && !street && (every || lets || p.atv || named('atv'))) p.ask_atv = YEAR;
      if (!narrow && (p.ask_atv || p.wide)) p.ask_utv = YEAR;
      if (!street && (every || lets || single || p.motorcycle || named('motorcycle'))) p.ask_motorcycle = YEAR;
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

  // A state's trail with closed days runs on the route (state_trail, state_off: tools/shared_seasons.py). The two records disagree on the days the Forest Service lists
  // and the state does not: the stricter counts, so those days are moved from "listed" to "may be open" (ask_). state_ask: these days, for the popup.
  var STARTS = [0, 31, 60, 91, 121, 152, 182, 213, 244, 274, 305, 335];
  function yearOf(text) {                  // "11/01-04/30" as 366 yes or no
    var on = [], i;
    for (i = 0; i < 366; i++) on.push(false);
    (text || '').split(',').forEach(function (s) {
      var m = /^(\d\d)\/(\d\d)-(\d\d)\/(\d\d)$/.exec(s);
      if (!m) return;
      var a = STARTS[m[1] - 1] + +m[2] - 1, b = STARTS[m[3] - 1] + +m[4] - 1;
      for (i = a; ; i = (i + 1) % 366) { on[i] = true; if (i === b) break; }
    });
    return on;
  }
  function spell(on) {                     // and back; "" for never
    if (on.every(Boolean)) return YEAR;
    function day(i) { var m = 11; while (STARTS[m] > i) m--; return ('0' + (m + 1)).slice(-2) + '/' + ('0' + (i - STARTS[m] + 1)).slice(-2); }
    var out = [], i, j;
    for (i = 0; i < 366; i++) if (on[i] && !on[(i + 365) % 366]) { for (j = i; on[(j + 1) % 366]; j++); out.push(day(i) + '-' + day(j % 366)); }
    return out.sort().join(',');
  }
  function state(p) {
    if (!p.state_off || p.state_ask) return p;
    // State closures through the end of February include leap day.
    p.state_off = p.state_off.replace(/-02\/28(?=,|$)/g, '-02/29');
    var off = yearOf(p.state_off), all = yearOf('');
    if (p.nodates) { p.state_ask = p.state_off; return p; }           // nothing is listed for sure in any case
    [['car', ['ask_sedan']], ['jeep', ['ask_car']], ['atv', ['ask_atv', 'ask_utv']], ['motorcycle', ['ask_motorcycle']]].forEach(function (k) {
      if (!p[k[0]]) return;
      var on = yearOf(p[k[0]]), both = on.map(function (yes, i) { return yes && off[i]; }), left = spell(on.map(function (yes, i) { return yes && !off[i]; }));
      if (!both.some(Boolean)) return;
      both.forEach(function (yes, i) { if (yes) all[i] = true; });
      if (left) p[k[0]] = left; else delete p[k[0]];
      k[1].forEach(function (ask) { if (ask !== 'ask_utv' || WIDTH50.indexOf(String(p.symbol)) < 0) p[ask] = spell(yearOf(p[ask]).map(function (yes, i) { return yes || both[i]; })); });
    });
    p.state_ask = spell(all);
    if (!p.state_ask) delete p.state_ask;
    return p;
  }
  function stateWords(p) {                 // both records in words, for the popup and the saved files
    return !p.state_ask ? '' : p.nodates ? 'The state\u2019s ' + (p.state_trail || 'trail') + ' runs on this route and is closed ' + dates(p.state_off) + '.' :
      'The Forest Service lists it on days when the state\u2019s ' + (p.state_trail || 'trail') + ', which runs on it, is closed: ' + dates(p.state_ask) + '. On those days nothing is certain. Ask the ranger district and the state before you go.';
  }

  // Idaho Parks' own words on a line (state, said) that shut out a vehicle, also where BLM or the Forest Service lists it: p.bars, letters of c (cars), m, a, u.
  // Its "no" beats a listed "yes": dashed, never green. p.doubt: the same letters where its dates and the Forest Service's share no day.
  // For every kind of line, once, before settle(). bars() in tools/build_routes.py reads the words the
  // same way for the planner: change both.
  function barred(p) {
    var out = p.doubt || '', said = p.said || '', dated = CLASSES.some(function (k) { return p[k] && p[k] !== YEAR; }) || /\b(closed|open) \w+ \d/i.test(p.note || '');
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
  // ---- A limit in a record's own words ("note"), for one vehicle on one day. The one reading of it: for the popup, the saved files, "What are you driving?" and the planner.
  var USES = { motorcycle: ['Motorcycle single track', 'ATV trail', 'UTV trail', 'All vehicles'], atv: ['ATV trail', 'UTV trail', 'All vehicles'], utv: ['UTV trail', 'All vehicles'], car: ['All vehicles'] };      // the kinds of BLM trail each may use
  var ASK = 'People ride here, but BLM has no decision on record yet. Check with the field office';      // tools/blm_public.py writes it
  var MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
  var DAY = '(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\\.? ?(\\d{1,2})(?:st|nd|rd|th)?|(\\d{1,2})/(\\d{1,2}))(?![\\d/])', SPAN = DAY + ' ?(?:-|to|through) ?(?:sunrise )?' + DAY;
  var HOURS = '( between \\d+ ?[ap]\\.?m\\.? and \\d+ ?[ap]\\.?m\\b\\.?| \\d+(?::\\d+)? ?[ap]\\.?m\\b\\.?(?: - \\d+(?::\\d+)? ?[ap]\\.?m\\b\\.?)?)?';
  var WIDE = /only vehicles (\d+) inches wide or less|\bopen to (\d+) ?in(?:ch(?:es)?)? wide vehicles|(?:\blimited (?:by|to) )?\b(\d\d) ?(?:inches|in\b\.?|") ?(?:wide )?or less|only vehicles under (\d+) inches wide/gi;
  // No motor vehicle at all, on any day. "Closed to motor vehicles from January 1 - April 30" is a closure with dates, read by spans()
  var NEVER = new RegExp(['impassable', 'closed to (?:public )?motor vehicles(?!,? ?(?:from|between|for)? ?' + SPAN + ')', 'not for motor vehicles', 'foot and horse only', 'not open to public driving', 'not driveable', '\\badmin(?:istrative)? use only', 'management use only',
    'limited to authorized\\/permitted user', '\\bno vehicles\\b', 'non-mechanized', 'e-bikes allowed with shared non-motorized use', 'state parks list it for (?:hikers|bicycles|horses)', 'closed by its travel plan', 'game retrieval only', 'hunter access in season only', 'tracked over-snow vehicles only', 'mountain bike trail', '\\blist(?:s it)?(?:, [^:]*)?: (?:for hikers|for horses|closed)', '^closed\\.?$'].join('|'), 'i');
  // Words that name the machines a route is for: who may, the rest may not
  var ONLY = [[/\bATVs and motorcycles only, no cars/gi, 'atv motorcycle utv?'], [/single track, limited to motorcycles, e-bikes, bikes,? and shared non-motorized/gi, 'motorcycle'], [/\bmotorcycles only/gi, 'motorcycle'], [/\bATVs only/gi, 'atv'],
    [/motorized limited to UTV or smaller(?: and shared non-motorized)?|motorized limited to UTV\/ATV, motorc[a-z]* and e-bike,? and shared non-motorized/gi, 'utv atv motorcycle'], [/motorized limited to ATV or smaller(?: and shared non-motorized)?/gi, 'atv motorcycle'],
    [/\bopen to motorcycles(?= from)/gi, 'motorcycle'], [/, open to shared non-motorized year round/gi, 'car utv atv motorcycle'], [/street-legal vehicles only(?:, no ATVs or UTVs)?/gi, 'car'],      // a dirt bike as sold has no plate
    [/closed to off-highway riding; only designated county roads and highways are open/gi, 'car?']];
  function bare(note) { return String(note || '').replace(/^OpenStreetMap: |\b(BLM|State record|Park rule): /g, '').split(ASK).join(''); }
  function every() { var out = []; for (var m = 1; m <= 12; m++) for (var i = 1; i <= new Date(2024, m, 0).getDate(); i++) out.push(m * 100 + i); return out; }
  var YEARDAYS = every(), read = {}, LAST = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];      // days of the months
  // The words that may go with a closing phrase, all of them seen in the records. The phrase ends at the next comma, semicolon or full stop, and anything in it or beside it that is not
  // on these short lists stays in the note, as a limit nobody has read ("Permit required, closed January 1 - April 30").
  var LEAD = /^ *(?:(?:the )?(?:route|road|trail|area) is |limited by route |(?:subject to|limited by) the (?:egin-hamer|teton river no|stinking springs) human entry (?:winter )?)?$/i;
  var AFTER = /^ ?(?:to all(?: motorized)? use|to (?:public )?motor vehicles)?,? ?(?:from|between|for)? ?$/i;
  var REASON = '( due to (?:idaho )?(?:fish (?:&|and) game|wildlife|big game|winter|mud|snow|seasonal)(?: winter range)? closures?(?= *(?:[.;,]|$)))?';
  // The days a note closes, and the note without the words that say so. hour: closed for a part of the day only, which counts as closed: better left out than wrong
  function spans(note) {
    if (Object.prototype.hasOwnProperty.call(read, note)) return read[note];
    var out = { shut: {}, hour: {}, any: false, rest: '' };
    function real(m) { return [0, 4].every(function (i) { var month = m[i] ? MONTHS.indexOf(m[i].toLowerCase()) + 1 : +m[i + 2], n = m[i] ? +m[i + 1] : +m[i + 3]; return month > 0 && month < 13 && n > 0 && n <= LAST[month - 1]; }); }      // "March 35": no day of the year, so the words stay, as a limit nobody can read
    function take(m, hour, open) {
      var n = function (i) { return m[i] ? (MONTHS.indexOf(m[i].toLowerCase()) + 1) * 100 + +m[i + 1] : +m[i + 2] * 100 + +m[i + 3]; }, a = n(0), b = n(4);
      if (b === 228) b = 229;              // a closure to February 28 is one to the end of the month
      out.any = true;
      YEARDAYS.forEach(function (d) {
        var inside = a <= b ? d >= a && d <= b : d >= a || d <= b;
        if (inside === !open) { if (hour) out.hour[d] = 1; else out.shut[d] = 1; }
      });
    }
    // "Closed During Winter Conditions": December to March, as in a name. "Closed 12 to 05": from the first day of one month to the last of the other
    var text = bare(note).replace(/\bclosed (?:in|for|during) (?:the )?winter(?: conditions)?\b/gi, 'closed 12/01-03/31').replace(/\bclosed (0?[1-9]|1[0-2]) to (0?[1-9]|1[0-2])(?= *(?:[.;]|$))/gi, function (all, a, b) { return 'closed ' + a + '/01-' + b + '/' + LAST[b - 1]; });
    out.rest = text.replace(new RegExp('([^.;,]*?)(?:\\bclos(?:ed|ure)\\b|\\bno motorized\\/mechanized\\b)([^.;]*?)' + SPAN + HOURS + REASON, 'gi'), function () {
      if (!real([].slice.call(arguments, 3, 11))) return arguments[0];
      take([].slice.call(arguments, 3, 11), arguments[11], false);
      return (LEAD.test(arguments[1]) ? '' : arguments[1]) + (AFTER.test(arguments[2]) ? '' : arguments[2]);
    }).replace(new RegExp('((?:^|[.;]) *open [^.;,]*?\\brifle season(?: only)?)(?:\\. ?bike| -)? ?' + SPAN, 'gi'), function () {      // an opening: who may use it then is not said, so the words stay as a limit
      if (!real([].slice.call(arguments, 2, 10))) return arguments[0];
      take([].slice.call(arguments, 2, 10), '', true);
      return arguments[1];
    }).replace(new RegExp('((?:^|[.;]) *)(?:open|lists a season),?(?: from)? ' + SPAN, 'gi'), function () {
      if (!real([].slice.call(arguments, 2, 10))) return arguments[0];
      take([].slice.call(arguments, 2, 10), '', true);
      return arguments[1];
    }).replace(new RegExp('^( *) from ' + SPAN, 'i'), function () {        // "Open to motorcycles from 4/11-9/19", once the machine is read
      if (!real([].slice.call(arguments, 2, 10))) return arguments[0];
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
    text = text.replace(WIDE, function (all, a, b, c, under) {
      var inches = +(a || b || c || under);
      if (under && kind === 'atv' && inches === 50) tight = true;        // only the smaller ATVs fit
      else if (inches < (room === undefined ? 999 : room) || under && inches === room) not = true;        // no car is known to fit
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
    return { part: !when.shut[d], on: YEARDAYS.filter(function (n) { return !when.shut[n] && !when.hour[n]; }), days: out.filter(function (r) { return r[0] !== 229 || r[1] !== 229; }).map(function (r) { return [r[0] === 229 ? 301 : r[0], r[1] === 229 ? 228 : r[1]].map(function (n) { return two(Math.floor(n / 100)) + '/' + two(n % 100); }).join('-'); }).join(',') };
  }
  // '' or "closed today, listed 04/16 to 11/30". when: "today", "on Dec 27, 2026". other: what the verdict is on the days left open: only "listed" may be promised, everything else is "ask first"
  function closedText(note, d, when, other) {
    var rest = openRest(note, d), now = !rest ? '' : (rest.part ? 'closed at some hours ' : 'closed ') + when;
    if (!rest || !rest.days) return now;
    var r = other(rest.on), y = r.why;
    if (r.v !== 'listed' && !(r.v === 'limited' && y.width && !y.unread)) return now + ', ask first about other days';
    return now + (rest.part ? ', listed at all hours ' : ', listed ') + dates(rest.days) + (y.width ? ', ' + widthText(note) : '');
  }

  // ---- What a road's or trail's own name says. roads.closed_name() in tools/roads.py decides the same when a square is built ("shut"), with a few forms less; a Forest Service route with dates of its own goes by its record.
  var PARTLY = /\bclosed (to (?!all\b|(the )?public|every)|(in |for |during )?(the )?(winter|season|mud|spring)|(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec|\d\d?[\/-]))/i;
  function shutName(name) {                  // closed or abandoned, for everybody
    name = String(name || '').trim();
    return /[([][^)\]]*\b(closed|abandoned)\b|^(closed|abandoned|temporarily closed)( roads?| rd| old road| runway| atv link|( jeep)? trail)?\b[\s()\d*.]*(\(.*)?$|\bclosed road$|- *(closed|abandoned)( section)?$|^abandoned\b(?! (rail\w*|beaver|mines?|mining|logging|tram\w*|town|homestead|quarry|canal)\b)|^closed *-|\bclosed( indefinitely| permanently| \d{4}| at [^,;]* for (restoration|repairs?))?$|\b(decommissioned|discontinued)\b/i.test(name) &&
      !(PARTLY.test(name) && !/\babandoned\b/i.test(name));
  }
  // The days a name closes, for everybody: "(Closed in Winter)" is December 1 to March 31, "(Closed May 1 - October 31)" and "(Closed May - October)" are those days. A season or a date these lines
  // cannot turn into days ("Closed in Mud Season", "Closed 4/19/2024") counts every day. '' where it names no days, or only closes the route to some machines. name_days() in tools/build_routes.py
  // reads the roads of OpenStreetMap the same way: change both.
  var WINTER = '12/01-03/31', NAMEDAY = '(?:(jan|feb|mar|apr|may|jun|jul|aug|sep|oct|nov|dec)[a-z]*\\.?(?: (\\d{1,2})(?:st|nd|rd|th)?(?!\\d))?|(\\d{1,2})/(\\d{1,2})(?![\\d/]))',
    NAMESPAN = new RegExp(NAMEDAY + ' ?(?:-|\u2013|to|through) ?' + NAMEDAY, 'gi');
  function nameDays(name) {
    var said = /\bclosed\b(?! to (?!all\b|(?:the )?public|every))[^)\]]*/i.exec(name || ''), out = [], m, two = function (n) { return (n < 10 ? '0' : '') + n; };
    if (!said || shutName(name)) return '';
    if (/\bclosed (in |for |during )?(the )?winter/i.test(said[0])) out.push(WINTER);
    function day(i, last) { var month = m[i] ? MONTHS.indexOf(m[i].toLowerCase()) + 1 : +m[i + 2]; return month < 1 || month > 12 ? '' : two(month) + '/' + two(m[i] ? +m[i + 1] || (last ? LAST[month - 1] : 1) : +m[i + 3]); }
    NAMESPAN.lastIndex = 0;
    while ((m = NAMESPAN.exec(said[0]))) if (day(1) && day(5, true)) out.push(day(1) + '-' + day(5, true));
    return out.length ? out.join(',') : PARTLY.test(name) ? YEAR : '';
  }
  // The words after "closed to", as far as they shut somebody out: "motorcycles and ATVs"
  function closedTo(name) { var m = /\bclosed to ([^)\]]*)/i.exec(name || ''); return m ? m[1].split(/;|\b(?:open|except|but)\b/i)[0] : ''; }
  function named(name, kind, d) {            // is it closed to this vehicle that day, by its name? kind: a machine or 'bicycle'
    name = String(name || '');
    if (Array.isArray(d)) return d.some(function (n) { return named(name, kind, n); });
    if (!/\b(closed|abandoned|decommissioned|discontinued)\b/i.test(name)) return false;
    var who = closedTo(name), has = function (r) { return r.test(who); };
    return shutName(name) || inDates(nameDays(name), d) || (kind !== 'bicycle' && (has(/^(motor(?! ?-?(cycle|bike))|vehic|traffic)/i) || (kind === 'car' ? has(/\bcars\b/i) : has(/\bohv/i) ||
      (kind === 'motorcycle' ? has(/\bmotor ?-?(cycle|bike)|\bdirt ?bike/i) : has(/\batv/i) || (kind === 'utv' && has(/\butv/i))))));
  }
  var SHUT_WORDS = 'Its name says closed or abandoned. Do not count on it: ask the land manager.';
  // The BLM inventory lists motor access, but the trailhead guidance is more specific.
  function openStatus(p, limits) {
    if (p.url === 'https://www.blm.gov/visit/hells-revenge-trailhead')
      return 'BLM lists motor access but advises against ATVs';
    if (p.url === 'https://www.blm.gov/visit/fins-and-things-trailhead')
      return 'BLM lists motor access. One way, with daylight limits south of Sand Flats Road';
    return 'BLM lists it as open to all motor vehicles' + (limits ? ', with limits' : '');
  }
  function nameSays(name) {                  // the words for the popup, or ''
    var days = nameDays(name);
    return shutName(name) ? SHUT_WORDS : days === WINTER ? 'Its name says closed in winter. No dates are on record: this map counts December to March.' : days === YEAR ? 'Its name says closed for a time this map cannot read. Ask the land manager.' :
      days ? 'Its name says closed ' + dates(days) + '.' : closedTo(name) && MOTORS.some(function (k) { return named(name, k, 715); }) ? 'Its name says ' + called(name) + '.' : '';
  }
  // No bicycles, on a line of the map or in a record of the planner: foot and horse only by Idaho Parks, or a closure "to all use", to "human entry" or to
  // "motorized/mechanized" use, on its days
  // A bicycle is kept off by "closed to all use", "human entry", "motorized/mechanized" (mechanized means bicycles), "no bicycles" or "impassable"; "motorized" alone never is about bicycles.
  // Each closure by itself: the dates of "closed to all motorized use" are not those of "closed to all use" beside it
  function clauses(note) { return note.split(/[.]+ +(?=[A-Z]|closed to )|; *|, *(?:and )?(?=[Cc]losed to )| and (?=closed to )/); }
  function noBikes(p, d) {
    if (Array.isArray(d)) return d.some(function (n) { return noBikes(p, n); });
    return /no bicycles|foot and horse only|\bimpassable\b/i.test((p.state || '') + ' ' + (p.note || '')) || (/\bclos(ed|ure) to all use\b|human entry|no motorized\/mechanized/i.test(p.note || '') &&
      clauses(p.note).some(function (part) {
        var when = /\bclos(ed|ure) to all use\b|human entry|no motorized\/mechanized/i.test(part) && spans(part);
        return when && (!when.any || !!when.shut[d] || !!when.hour[d]);
      }));
  }
  // Badin Lake's order closes its OHV trails to bicycles too, December 15 through March 31 (layers/permits.json, "badin-lake-ohv"; tools/check_vehicles.js compares the two)
  var BADIN = { park: 'badin', from: 1215, to: 331 };
  function parkShut(park, kind, d) { return park === BADIN.park && kind === 'bicycle' && [].concat(d).some(function (n) { return n >= BADIN.from || n <= BADIN.to; }); }

  // ---- THE VERDICT: what the records together say for one machine (or 'bicycle') on one day, or on several days at once. The only place where dates, limits, names, two records that disagree and
  // the kind of vehicle meet. "What are you driving?", the trip planner, the rows of the popup and the saved file all take it from here, and none of them weighs a record itself.
  //   layer: 'mvum_roads', 'mvum_trails' (after settle()), 'trails' or 'roads_added'. days: 715, or [{ d: 715, text: 'today' }, ...]: the strictest day holds, with its own words (day)
  //   v:     'closed' that day, 'no' (listed for other machines only), 'doubt' (the records disagree or do not settle it), 'limited' (listed, with a limit the visitor must read), 'listed', 'none' (no word on this machine)
  //   why:   the reasons, as { bars: true }. ever: the reasons of every day asked for, also of days that are not the strictest
  //   draw:  'green', 'dashed', 'plain' (the map's own line) or 'hidden' in "What are you driving?"
  var RANK = ['none', 'listed', 'limited', 'doubt', 'no', 'closed'], MOTORS = ['car', 'utv', 'atv', 'motorcycle'], LETTER = { car: 'c', motorcycle: 'm', atv: 'a', utv: 'u' };
  var CLASS = { motorcycle: ['Motorcycle', 'Trials Bike'], atv: ['Quad'], utv: ['Side By Side'], car: ['4-Wheel Drive'] };      // the classes of Utah's trail list
  function inDates(v, d) {                   // "06/16-09/14", or more than one: also over New Year
    return String(v || '').split(',').some(function (r) {
      var a = +r.slice(0, 2) * 100 + +r.slice(3, 5), b = +r.slice(6, 8) * 100 + +r.slice(9, 11);
      return r.length === 11 && (a <= b ? d >= a && d <= b : d >= a || d <= b);
    });
  }
  function onDay(layer, p, kind, d) {
    var why = {}, forest = layer.indexOf('mvum') === 0, note = kind === 'utv' && /^ON/.test(p.src || '') ? (p.note || '').replace(/^ATVs only(\. |$)/, '') : p.note || '',      // tools/ontario.py writes that where the record lists no motorcycles: it says nothing of side-by-sides
      shut = !!(p.shut || p.nameshut || shutName(p.name));
    function out(v, reason) { if (reason) why[reason] = true; return { v: v, why: why }; }
    var byName = !shut && named(p.name, kind, d);
    if (kind === 'bicycle') {                // no list names bicycles: only what closes a route to them counts
      if (shut) return out('closed', 'shut');
      if (byName) return out('closed', 'name');
      if (p.wilderness) return out('closed', 'wilderness');
      if (noBikes(p, d)) return out('closed', 'bikes');
      if (forest && parkShut(p.park, kind, d) || inDates(p.closed_on, d)) return out('closed', 'order');
      return p.old && /State record: Not for motor vehicles/.test(note) ? out('doubt', 'old') : out('none');
    }
    if (shut) return out('closed', 'shut');
    if (inDates(p.closed_on, d)) return out('closed', 'order');      // an order closes it on these days every year (Badin Lake, tools/fetch_mvum.py)
    if (p.second) {                          // only in the planner's files: the closure another agency has on record for the same track. The stricter of the two holds
      var other = limit(p.second, d, kind);
      if (other === 'not' && openRest(p.second, d)) other = 'closed';      // its dates count for the machines it leaves out too
      if (other === 'never' || other === 'closed') return out('closed', other === 'never' ? 'never' : 'dates');
      if (other === 'not') why.bars = true;  // it lists fewer machines: the two records differ
      if (other === 'unclear') why.unread = true;
    }
    var disputed = (p.bars || '').indexOf(LETTER[kind]) >= 0;      // Idaho Parks' record shuts this machine out
    if (forest) {
      var narrow = WIDTH50.indexOf(String(p.symbol)) >= 0, k = kind === 'car' ? 'jeep' : kind === 'utv' ? 'atv' : kind, on = !(narrow && kind === 'utv') && inDates(p[k], d);
      if (!on && !inDates(p['ask_' + kind], d)) return narrow && kind === 'utv' && (p.atv || p.ask_atv) ? out('no', 'width') : p[k] && !(narrow && kind === 'utv') || p['ask_' + kind] ? out('closed', 'dates') : out('no', 'use');
      if (byName) why.name = true;           // the record lists it, its own name says closed: the two disagree
      if (disputed && (on || kind === 'car' && p.car)) why.bars = true;
      if (on && kind === 'car' && !inDates(p.car, d)) why.clear = true;
      if (!on) { why.undated = true; if (p.nodates) why.nodates = true; if (inDates(p.state_off, d)) why.season = true; if (p.wide && (kind === 'car' ? !p.car : kind === 'utv')) why.wide = true; }
      return out(!on || why.name || why.bars ? 'doubt' : why.unread ? 'limited' : 'listed');
    }
    if (byName) return out('closed', 'name');
    var road = layer === 'roads_added', says = limit(note, d, kind), may = USES[kind].indexOf(p.use) >= 0, asked = !road && !p.motor && note.indexOf(ASK) >= 0;
    if (p.kind === 'closed' && road || p.status === 'Closed') return out('closed', 'status');
    if (p.wilderness && !road) return out('closed', 'wilderness');
    if (says === 'never') return out('closed', 'never');
    if (says === 'closed') return out('closed', 'dates');
    if (says === 'not') {
      if (/street-legal vehicles only/i.test(note)) { why.street = true; if (openRest(note, d)) return out('closed', 'dates'); if (limit(note.replace(/street-legal vehicles only(?:, no ATVs or UTVs)?/gi, ''), d, kind) === 'unclear') why.unread = true; }
      if (tightest(note) <= 50 && kind === 'utv' && p.use !== 'Motorcycle single track' && !/motorcycles only/i.test(note)) why.width = true;
      return out('no', 'use');
    }
    if (says === 'unclear') why.unread = true;
    if (says === 'width') why.width = true;
    if (road) {
      if (!p.open) return why.unread ? out('limited', 'unlisted') : out('none');
      if (disputed) why.bars = true;
      if (p.via) why.via = true;
      return out(why.bars || why.via ? 'doubt' : why.unread || why.width ? 'limited' : 'listed');
    }
    // Nobody lists it for motors, and the record speaks of a closure in words that cannot be read, not of a part of the year: closed, never "no record"
    if (!p.motor && !asked && why.unread && /^(BLM|State record): .*\bclos(?:ed|ure)\b/i.test(note) && !/part of the year|at times|not listed|season|winter|\d\/\d/i.test(note)) return out('closed', 'never');
    if (!p.motor && !asked) return out('none');
    var byList = (p.by || p.unsure || p.park === 'hatfield') && !p.listed;      // only a state's list, OpenStreetMap or USGS's copy of a record has it, and this line is not from the list of the agency that runs the trail ("listed", tools/west_virginia.py)
    if (asked && byList) why.by = true;
    if (asked) return p.use ? may ? out('doubt', 'asked') : out('no', 'use') : kind === 'car' ? out('none') : out('doubt', 'asked');
    if (p.vehicle === '4x4 route' || p.status === 'Open' && CLASS[kind].indexOf(p.vehicle) >= 0) return out('doubt', 'inventory');
    if (!p.use) return p.vehicle || kind === 'car' && !why.unread ? out('none') : out('doubt', 'nouse');
    if (kind === 'utv' && p.use === 'ATV trail') {
      var wide = atvTrail(p, note);
      if (wide === 'narrow') return out('no', 'width');
      why.ask = true;
      if (wide === 'apart') return out('no', 'use');
      if (wide === 'named') why.named = true;
    } else if (!may) return out('no', 'use');
    if (p.via) why.via = true;
    if (byList) why.by = true;
    if (/State record: motor vehicles allowed/.test(note)) why.state = true;
    if (disputed && may && !p.by && !why.state) why.bars = true;
    return out(why.ask || why.via || why.by || why.state || why.bars ? 'doubt' : why.unread || why.width ? 'limited' : 'listed');
  }
  // An "ATV trail" and a UTV over 50 inches: what the source itself says of it. A source that keeps UTVs apart and does not name them here says no; silence is a doubt, never "closed".
  function atvTrail(p, note) {
    var by = p.by || '';
    if (/^Idaho Parks/.test(by) && /50 inches wide or less/.test(p.state || '')) return 'narrow';      // the class of its list
    if (/^(Minnesota|Michigan) state trail records/.test(by)) return 'narrow';      // their record has a field for vehicles over 50 inches. All 1,786 of these trails say "N" there (USGS, 28 Dec 2026); state_motor() in tools/fetch_trails.py
    if (/\b(no|not|closed to|except|prohibit\w*|without)\b[^.;]*\bUTVs?\b|\bUTVs?\b[^.;]*\b(not|prohibit\w*|closed)\b/i.test(note)) return 'apart';
    if (/\bUTVs?\b/i.test(note)) return 'named';      // "Motorized limited to UTV or smaller"
    if (p.park === 'hatfield') return 'apart';          // West Virginia's list has a yes or no for UTVs
    return by || /^ON/.test(p.src || '') ? 'silent' : 'apart';      // no by: BLM's own list, which has a class for UTVs
  }
  function verdict(layer, p, kind, days) {
    var best = null, ever = {};
    [].concat(days).forEach(function (day) {
      var r = onDay(layer, p, kind, day.d || day), less = best ? RANK.indexOf(r.v) - RANK.indexOf(best.v) : 1, soft = RANK.indexOf(r.v) < 4 && best && RANK.indexOf(best.v) < 4;
      Object.keys(r.why).forEach(function (w) { ever[w] = true; });
      if (soft) Object.keys(best.why).forEach(function (w) { r.why[w] = true; });      // a doubt of one day and a limit of the other: both are said
      if (less > 0) { r.day = day.d ? day : { d: day, text: '' }; best = r; } else if (soft) best.why = r.why;
    });
    best.ever = ever;
    var road = layer === 'roads_added', main = road && p.kind === 'main' && !p.open, off = best.v === 'closed' || best.v === 'no';
    // A main road that a state lists for street-legal vehicles only, or with a limit nobody can read, stays on the map to find your way by (a tap says so); one that is closed that day does not.
    best.draw = kind === 'bicycle' ? (off ? 'hidden' : 'plain') : main && (best.v !== 'closed' && (!off || /State record: street-legal vehicles only/i.test(p.note) && !best.why.width)) ? 'plain' :
      off ? 'hidden' : best.v === 'listed' ? 'green' : best.v === 'none' ? (road ? 'plain' : 'hidden') : 'dashed';
    return best;
  }
  // For the ride view: lines with the same record share a number (vk), given as their file arrives, and a filter then only asks for numbers.
  var KEEP = { m: ['symbol', 'car', 'jeep', 'wide', 'atv', 'motorcycle', 'ask_car', 'ask_utv', 'ask_atv', 'ask_motorcycle', 'nodates', 'nameshut', 'bars', 'park', 'note', 'state_off'],
    t: ['motor', 'shut', 'wilderness', 'note', 'use', 'vehicle', 'status', 'by', 'via', 'bars', 'unsure', 'listed', 'park', 'closed_on'], r: ['shut', 'wilderness', 'note', 'open', 'kind', 'via', 'bars'] }, numbers = {}, kept = [null];
  function stamp(layer, p) {
    var q = {}, t = layer[0];
    KEEP[t].forEach(function (k) { if (p[k]) q[k] = p[k]; });
    if (/\b(closed|abandoned|decommissioned|discontinued)\b/i.test(p.name || '')) q.name = p.name;
    if (/no bicycles|foot and horse only/i.test(p.state || '')) q.state = 'no bicycles';
    if (p.use === 'ATV trail') { if (/50 inches wide or less/.test(p.state || '')) q.state = '50 inches wide or less'; if (/^ON/.test(p.src || '')) q.src = p.src; }
    var key = t + JSON.stringify(q);
    if (!numbers[key]) { numbers[key] = kept.length; kept.push({ layer: t === 'm' ? 'mvum' : layer, p: q, memo: {} }); }
    p.vk = numbers[key];
    return p;
  }
  function sorted(list, kind, days) {        // the numbers by how they are drawn
    var out = { green: [], dashed: [], plain: [], hidden: [] }, key = kind + days.join();
    list.forEach(function (n) { var k = kept[n]; if (k) out[k.memo[key] || (k.memo[key] = verdict(k.layer, k.p, kind, days).draw)].push(n); });
    return out;
  }
  // A record of the planner's file (tools/build_routes.py), as the line it was made from. field: reads its later parts
  function record(rec, field) {
    var p;
    if (rec[0] === 'B') {
      var road = rec[2] === 'open' || rec[2] === 'road', bars = rec.slice(4).filter(function (w) { return w !== 'land' && w !== '50'; })[0] || '', land = rec.indexOf('land', 4) > 0, note = rec[3] || '';
      p = { name: rec[1], note: note, bars: bars, old: !!rec.old };
      if (road) { if (rec[2] === 'open' || bars) p.open = true; p.kind = 'open'; } else { p.use = rec[2]; p.motor = !!rec[2] && note.indexOf(ASK) < 0; }
      if (land && (p.open || p.motor)) p.via = 'S';
      if ((p.motor && p.use || p.open) && LIMIT.test(note)) p.bars = 'cmau';      // as barred() reads the line itself
      return { layer: road ? 'roads_added' : 'trails', p: p };
    }
    p = settle({ symbol: rec[2].split('/')[0], car: field(rec, 'car'), motorcycle: field(rec, 'motorcycle'), atv: field(rec, 'atv'), jeep: field(rec, 'jeep'), wide: field(rec, 'wide'), name: rec[1], undated: field(rec, 'undated'), state_trail: field(rec, 'state_trail'), state_off: field(rec, 'state_off') });
    p.bars = field(rec, 'bars'); p.park = rec[6];
    if (field(rec, 'second')) p.second = p.note = field(rec, 'second');
    return { layer: rec[0] === 'R' ? 'mvum_roads' : 'mvum_trails', p: p };
  }

  // ---- The verdict in words
  // The court's closure of 24 March 2026 in the West Mojave: BLM's page, read 28 Dec 2026. It covers street-legal vehicles used for recreation too.
  // Which of these tracks are county roads is not on record, so the planner takes a car there only with a warning
  var RIDING = /closed to off-highway riding/i;
  var COURT = { why: 'Since March 24, 2026 a court order closes it to off-highway recreation. BLM counts street-legal vehicles used for recreation too. Designated county roads and highways stay open, but not for off-highway recreation.',
    link: 'https://www.blm.gov/programs/planning-and-nepa/plans-development/california/west-mojave-plan-route-network' };
  function court(note) { return RIDING.test(note || '') ? COURT : null; }
  function tightest(note) { var most = 999; bare(note).replace(WIDE, function (all, a, b, c, under) { most = Math.min(most, +(a || b || c || under)); return ''; }); return most; }
  function widthText(note, cap) {
    var inches = Math.min(tightest(note), cap || 999);
    return bare(note).toLowerCase().includes('only vehicles under ' + inches + ' inches wide')
      ? 'only under ' + inches + ' inches wide' : 'only ' + inches + ' inches wide or less';
  }
  function rowText(layer, p, kind, r) {      // one machine of a BLM or state trail or road
    var y = r.why, inches = widthText(p.note, p.use === 'ATV trail' ? 50 : 999), more = (y.width ? ', ' + inches : '') + (y.unread ? ', with a limit: read it below' : '');
    if (kind === 'utv' && r.v === 'no' && y.width && p.use === 'ATV trail' && /only vehicles under (50|60) inches wide/i.test(p.note || '')) return 'not listed for UTVs over 50 inches';
    if (r.v === 'closed') return y.never ? 'closed: read the limit below' : y.name ? 'closed ' + r.day.text + ', by its name' : y.dates ? closedText(p.note, r.day.d, r.day.text, function (days) { return verdict(layer, p, kind, days); }) : y.wilderness ? 'closed: in wilderness' : y.order ? 'closed ' + r.day.text + ', by order' : 'closed by its record';
    if (r.v === 'no') return RIDING.test(p.note || '') && kind !== 'car' ? 'closed to off-highway riding' : y.width ? inches : y.ask && p.park !== 'hatfield' ? 'BLM lists this for ATVs; not listed for a UTV over 50 inches: ask the field office about the width' : y.street && (USES.motorcycle.indexOf(p.use) >= 0 || !p.use) ? 'only if street legal' + (y.unread ? ', with a limit: read it below' : '') : 'not listed';
    if (RIDING.test(p.note || '')) return 'closed to recreation here too: read it below';
    if (layer === 'roads_added' && !p.open) return 'not listed as open' + more;
    if (r.v === 'none') return 'not listed';
    return (r.v !== 'doubt' ? 'listed' : y.named ? 'BLM’s note allows UTVs; ask about the width' : y.ask ? 'not listed for a UTV over 50 inches: ask' : y.via ? 'not listed here' : y.by ? (/^Idaho Parks/.test(p.by) ? 'only on Idaho Parks’ list' : p.unsure || /^Bureau of Land Management/.test(p.by || '') ? 'named in USGS’s copy of the record' : 'unconfirmed, ' + (/^OpenStreetMap/.test(p.by || '') || !p.by && p.src === 'O' ? 'only OpenStreetMap has it' : 'only a state’s list has it')) :
      y.state ? 'unconfirmed, only a state’s list has it' : y.asked ? 'no BLM decision on record yet' : 'uncertain, the records differ: ask first') + more;
  }
  var WHO = { car: ['jeep', 'Jeeps, cars and trucks'], utv: ['utv', 'UTVs'], atv: ['atv', 'ATVs'], motorcycle: ['moto', 'Motorcycles'] };
  // The popup's and the saved file's rows: [picture, who, what, verdict]. A road gets them when something limits it for one of them;
  // where its Status or the park's rule has said it all, or a main road is only for street-legal vehicles, they would repeat that.
  function rows(layer, p, days) {
    if (layer.indexOf('mvum') === 0) return words(p);
    if (p.shut || shutName(p.name)) return [];                    // its Status says so
    var road = layer === 'roads_added', all = MOTORS.map(function (kind) { return [kind, verdict(layer, p, kind, days)]; });
    if (road && all.every(function (a) { return a[1].v === 'listed' || a[1].v === 'none' || a[1].why.status; })) return [];
    if (road && !p.open && (/^Park rule/.test(p.note || '') || p.kind === 'main' && !all.some(function (a) { return a[1].v === 'closed' || a[1].v === 'limited'; }))) return [];
    return all.filter(function (a) { return road || a[0] !== 'car' || p.use === 'All vehicles'; }).map(function (a) { return WHO[a[0]].concat(rowText(layer, p, a[0], a[1]), a[1].v); });
  }
  // What the name of a saved track must say, or ''. kind: the machine picked, or nothing: then what holds for all, or a doubt about any. who: "ATVs"
  function flag(layer, p, kind, days, who) {
    var forest = layer.indexOf('mvum') === 0, road = layer === 'roads_added', all = (kind ? [kind] : MOTORS).map(function (k) { return verdict(layer, p, k, days); }), note = p.note || '';
    function has(w) { return all.some(function (r) { return r.why[w] && r.v !== 'no'; }); }
    var shut = all.filter(function (r) { return r.v === 'closed'; }), first = shut[0], some = all.filter(function (r) { return r.v !== 'no' && r.v !== 'none'; });
    if (kind === 'bicycle' && first) return first.why.shut || first.why.name ? 'closed by its name' : first.why.wilderness ? 'no motor vehicles or bicycles' : /no bicycles|foot and horse only/i.test((p.state || '') + note) ? 'no bicycles, foot and horse only' : 'closed to bicycles on ' + first.day.text;
    // No record closes it to bicycles, and none says that they may go either: what the record says of motor vehicles stays in the name, in words that are true for a rider of a bicycle too
    if (kind === 'bicycle') return flag(layer, p, '', days, '').replace(/^closed (?=on )/, forest || /\bmotor(?!ized\/mechanized)/i.test(note) ? 'closed to motor vehicles ' : 'closed ');
    if (first && (!forest || shut.length === some.length)) {
      if (first.why.shut) return forest ? 'its name says closed' : 'its name says closed or abandoned';
      if (first.why.name) return 'closed by its name';
      if (first.why.never) return /closed to (public )?motor vehicles/i.test(note) ? 'closed to motor vehicles' : /impassable/i.test(note) ? 'impassable' : /\bclosed\b/i.test(note) ? 'closed by its record' : 'not for motor vehicles';      // on foot it may be open: said in the name, not refused
      if (first.why.wilderness) return 'no motor vehicles or bicycles';
      return first.why.dates || first.why.order ? 'closed ' + (forest && kind ? 'to ' + who + ' ' : '') + 'on ' + first.day.text : 'closed';
    }
    if (kind && all[0].v === 'no') return forest ? 'not open to ' + who : /^Park rule.*street-legal/i.test(note) ? 'street-legal only, no ATVs or UTVs' : 'not listed for ' + who;
    if (kind && all[0].v === 'none' && !road) return 'not listed for ' + who;
    if (!kind && all.some(function (r) { return r.why.street; })) return /^Park rule/.test(note) ? 'street-legal only, no ATVs or UTVs' : 'street-legal vehicles only';
    if (!kind && !some.length && all.some(function (r) { return r.v === 'no'; })) return forest ? 'no dates in the record' : 'has limits, read the notes';      // no machine is listed for sure
    return has('name') ? 'its name says closed, ask first' : has('unread') || has('asked') ? 'has limits, read the notes' : kind && has('width') ? 'width limit, a UTV may not fit' : has('bars') || has('by') || has('state') || has('inventory') ? 'not confirmed open' :
      has('via') ? 'not on BLM land here, not listed' : has('nouse') ? 'vehicles not listed' : kind && has('ask') ? 'not listed for ' + who : kind && has('undated') ? 'not certain for ' + who + ', read the notes' : has('season') && !all.some(function (r) { return r.v === 'listed'; }) ? 'not certain on ' + [].concat(days)[0].text + ', read the notes' : '';
  }
  // The reasons of the whole year for one machine, kept with the line
  var years = new WeakMap();
  function ever(layer, p, kind) {
    var had = years.get(p);
    if (!had) years.set(p, had = {});
    return had[kind] || (had[kind] = verdict(layer, p, kind, YEARDAYS).ever);
  }
  // The machines whose listing by the land's own agency another record disputes, as letters of "cmau": for the warning under the rows
  function doubted(layer, p) { return !p.bars ? '' : ['car', 'motorcycle', 'atv', 'utv'].filter(function (k) { return ever(layer, p, k).bars; }).map(function (k) { return LETTER[k]; }).join(''); }
  // A Forest Service route whose name closes it on a day that its record lists ("Loop (Closed in Winter)", all year): the two disagree, and both are said
  function called(name) {
    var days = nameDays(name);
    return days === WINTER ? 'closed in winter' : days && days !== YEAR ? 'closed ' + dates(days) : closedTo(name) ? 'closed to ' + closedTo(name).trim().toLowerCase().replace(/\b(atv|utv|ohv)/g, function (w) { return w.toUpperCase(); }) : 'closed';
  }
  function nameDiffers(p) {                  // the sentence for the popup and the saved file, or ''
    var said = [], add = function (v) { if (v && said.indexOf(v) < 0) said.push(v); };
    if (!/\bclosed\b/i.test(p.name || '')) return '';
    MOTORS.forEach(function (kind) { if (ever('mvum', p, kind).name) { add(p[{ car: 'jeep', utv: 'atv' }[kind] || kind]); if (kind === 'car') add(p.car); } });
    return said.length ? 'Its name says ' + called(p.name) + '; the record says ' + said.map(dates).join(' or ') + ': ask the ranger district.' : '';
  }
  // The rows of a Forest Service route, after settle(): the record's days for each machine, and what disputes them on any of those days
  function words(p) {
    return seasons(p).map(function (r) {
      if (p.nameshut || p.nodates || !p.bars && !/\bclosed\b/i.test(p.name || '') || !/^(all year|\d\d\/)/.test(r[2])) return r;
      var why = ever('mvum', p, { jeep: 'car', utv: 'utv', atv: 'atv', moto: 'motorcycle' }[r[0]]);
      return [r[0], r[1], r[2] + (why.name ? ', but its name says ' + called(p.name) : '') + (why.bars ? ', but the records differ: ask first' : '')];
    });
  }
  function seasons(p) {                    // the days a state's closed season takes away
    var out = rowsOf(p);
    if (!p.state_ask || p.nodates) return out;
    return out.map(function (r) {
      var k = r[1] === 'Passenger cars' ? ['car', 'ask_sedan'] : r[0] === 'jeep' ? ['jeep', 'ask_car'] : r[0] === 'utv' ? ['atv', 'ask_utv'] : r[0] === 'atv' ? ['atv', 'ask_atv'] : ['motorcycle', 'ask_motorcycle'];
      return !p[k[1]] || /only 50 inches|4x4s over/.test(r[2]) ? r : [r[0], r[1], (p[k[0]] ? dates(p[k[0]]) + '. Not' : 'not') + ' certain ' + dates(p[k[1]]) + (r[0] === 'utv' && / 62 inches/.test(p.rule || '') ? ', only 62 inches wide or less' : '')];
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
  // Names of roads and trails, compared in one way by the map (js/permits.js) and the trip planner (js/plan-worker.js).
  // plain: "Mt. Baker Hwy" and "Mount Baker Highway" are both "mount baker highway"
  var LONG = { rd: 'road', trl: 'trail', tr: 'trail', hwy: 'highway', hiway: 'highway', mt: 'mount', mtn: 'mountain', mtns: 'mountains', ave: 'avenue', av: 'avenue', blvd: 'boulevard', pkwy: 'parkway', ln: 'lane', cyn: 'canyon', crk: 'creek', ck: 'creek', spgs: 'springs', spg: 'spring', ft: 'fort', pt: 'point', rte: 'route', rt: 'route' };
  var SIDES = { n: 'north', s: 'south', e: 'east', w: 'west' };
  function plainName(name) {
    var all = String(name || '').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g, '').replace(/['\u2019]/g, '').replace(/[^a-z0-9]+/g, ' ').trim().replace(/(^| )0+(?=\d)/g, '$1').split(' ');
    return all.map(function (w, i) {
      var last = i === all.length - 1;
      if (w === 'st') return last && i ? 'street' : i ? w : 'saint';
      if (w === 'dr') return last && i ? 'drive' : w;
      if (SIDES[w] && !last && !i && /^[a-z]{2}/.test(all[1])) return SIDES[w];
      return i || w === 'mt' || w === 'ft' || w === 'pt' ? Object.prototype.hasOwnProperty.call(LONG, w) ? LONG[w] : w : w;
    }).join(' ');
  }
  // The name without the word for its kind: "Camp Rock Rd" and "Camp Rock Road" are "camp rock". loose: without the side as well, so that "South Puerto Blanco" is Puerto Blanco Drive
  // and "Volcano Highway" is Volcano Road. The word "trail" stays: Skyline Trail is not Skyline Drive.
  function core(name, loose) {
    var n = plainName(name), kind = loose ? /( (road|street|avenue|drive|highway|lane|way|route|byway|parkway|scenic|loop))+$/ : / (road|street|avenue|drive)$/, side = /^(north|south|east|west) (?=[a-z])|( (north|south|east|west))+$/g;
    return loose ? n.replace(side, '').replace(kind, '').replace(side, '').trim() : n.replace(kind, '');
  }
  // One road by two forms of its name: "Volcano", "Volcano Highway" and "S Volcano Rd". North Pine Road is not South Pine Road
  function alike(a, b) {
    function side(n) { return (/^(north|south|east|west) (?=[a-z])/.exec(n) || / (north|south|east|west)$/.exec(n) || [])[1] || ''; }
    var x = plainName(a), y = plainName(b), c = core(x, true);
    return !!c && c === core(y, true) && (!side(x) || !side(y) || side(x) === side(y));
  }
  // Every name in one label: "Chalk Creek (closed winters) (FR 0100)" is also "Chalk Creek" and "FR 0100"
  function parts(name) {
    var n = String(name || ''), at = n.indexOf('('), out = [n];
    if (at < 0) n.split(';').forEach(function (x) { if (x !== n) out.push(x); });
    else { out.push(n.slice(0, at)); (n.match(/\([^()]*\)/g) || []).forEach(function (x) { x.slice(1, -1).split(/[,;]/).forEach(function (y) { out.push(y); }); }); }
    return out.map(function (x) { return x.trim(); }).filter(Boolean);
  }
  // The day a list was saved on this device, on the visitor's own calendar. X-BCM-Saved-At: the moment; X-BCM-Saved, all that older saves have: the day in Greenwich.
  // null: not marked at all, '': marked, but nobody can say when
  function savedDay(headers) {
    var at = headers.get('X-BCM-Saved-At'), day = headers.get('X-BCM-Saved'), t = /^\d{4}-\d\d-\d\dT/.test(at || '') ? new Date(at) : new Date(NaN);
    if (!isNaN(t)) return [t.getFullYear(), ('0' + (t.getMonth() + 1)).slice(-2), ('0' + t.getDate()).slice(-2)].join('-');
    return at === null && day === null ? null : /^\d{4}-\d\d-\d\d$/.test(day || '') ? day : '';
  }
  return { savedDay: savedDay, alike: alike, parts: parts, plain: plainName, core: core, stateWords: stateWords, zones: zones, days: days, number: number, watchDay: watchDay, width50: WIDTH50, dates: dates, settle: settle, barred: barred, stamp: stamp, verdict: verdict, sorted: sorted, record: record,
    rows: rows, words: words, court: court, flag: flag, doubted: doubted, nameDiffers: nameDiffers, nameSays: nameSays, nameShut: SHUT_WORDS, shutName: shutName, ask: ASK, uses: USES, openStatus: openStatus,
    limit: limit, named: named, nameDays: nameDays, inDates: inDates, parkShut: parkShut, badin: BADIN };      // the last ones for the tests, and names of roads without a record
})();
if (typeof module !== 'undefined') module.exports = VEHICLES;        // for tests with node
