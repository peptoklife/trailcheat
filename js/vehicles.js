/* Trailcheat: which vehicles a Forest Service motor route lists, from the classes of its record (tools/fetch_mvum.py, classes()). The one place
   for this: the popup and the saved files (js/map.js, js/files.js), "What are you driving?" (js/ride.js) and the trip planner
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
      : (p.jeep || p.car ? 'c' : '') + (p.motorcycle ? 'm' : '') + (p.atv ? WIDTH50.indexOf(String(p.symbol)) >= 0 ? 'a' : 'au' : '');
    return lets.split('').filter(function (k) { return b.indexOf(k) >= 0; }).join('');
  }

  // The lines of the popup, after settle(): [picture, who, what]
  function words(p) {
    var out = plain(p);
    if (!p.state_ask || p.nodates) return out;
    return out.map(function (r) {          // the days the state's season takes away
      var k = r[1] === 'Passenger cars' ? ['car', 'ask_sedan'] : r[0] === 'jeep' ? ['jeep', 'ask_car'] : r[0] === 'utv' ? ['atv', 'ask_utv'] : r[0] === 'atv' ? ['atv', 'ask_atv'] : ['motorcycle', 'ask_motorcycle'];
      return !p[k[1]] || /only 50 inches|4x4s over/.test(r[2]) ? r : [r[0], r[1], (p[k[0]] ? dates(p[k[0]]) + '. Not' : 'not') + ' certain ' + dates(p[k[1]]) + (r[0] === 'utv' && / 62 inches/.test(p.rule || '') ? ', only 62 inches wide or less' : '')];
    });
  }
  function plain(p) {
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
  return { alike: alike, parts: parts, plain: plainName, core: core, zones: zones, days: days, number: number, watchDay: watchDay, width50: WIDTH50, dates: dates, settle: settle, words: words, barred: barred, doubted: doubted, stateWords: stateWords };
})();
if (typeof module !== 'undefined') module.exports = VEHICLES;        // for tests with node
