/* Trailcheat: finds the way for "Plan a trip" (js/plan.js), in a worker so the map never stands still. It reads the road
   network of each area (layers/<area>/routes.json, made by tools/build_routes.py from OpenStreetMap, ODbL) from this site
   and works on the device: no point, route or question goes anywhere.
   What a road's records say decides: a road marked private, closed or not for this vehicle is left out; a road with no
   record is used, but said to be one. Nothing here ever says that a road is open or legal.
   A closure that an agency's page tells in words (layers/permits.json, "shut") leaves its road out on its days; see "Closures" below. */
'use strict';

var REACH = 1600;                    // metres: a point farther than this from any road or trail it could use has no route
if (typeof importScripts === 'function') importScripts('vehicles.js');           // which vehicles a Forest Service record lists
var LISTS = typeof VEHICLES !== 'undefined' ? VEHICLES : require('./vehicles.js');        // the second: tests with node
var RAD = Math.PI / 180, MY = 111132, ROUND = 1e5;

// ---- The file: see tools/build_routes.py
function unpack(d) {
  function reader(text) {
    var s = atob(text), i = 0;
    function number() { var v = 0, k = 1, b; do { b = s.charCodeAt(i++); v += (b & 127) * k; k *= 128; } while (b > 127); return v; }
    return { number: number, signed: function () { var v = number(); return v % 2 ? -(v + 1) / 2 : v / 2; }, byte: function () { return s.charCodeAt(i++); } };
  }
  var N = d.count[0], E = d.count[1], x = Math.round(d.box[0] * ROUND), y = Math.round(d.box[1] * ROUND), r = reader(d.nodes), i, j;
  var a = { n: N, e: E, nx: new Int32Array(N), ny: new Int32Array(N), u: new Int32Array(E), v: new Int32Array(E), row: new Uint16Array(E), name: new Uint16Array(E),
    rec: new Uint16Array(E), flag: new Uint8Array(E), len: new Float32Array(E), at: new Int32Array(E + 1), tags: d.tags, names: d.names, recs: d.recs, stops: d.stops, box: d.box, from: d.from, land: d.land, bikes: d.bikes };      // bikes: its records say where bicycles are not allowed (tools/build_routes.py)
  for (i = 0; i < N; i++) { x += r.signed(); y += r.signed(); a.nx[i] = x; a.ny[i] = y; }
  r = reader(d.edges);
  var pts = [], last = 0;
  for (i = 0; i < E; i++) {
    last += r.number();
    a.u[i] = last; a.v[i] = last + r.signed();
    a.row[i] = r.number(); a.name[i] = r.number(); a.rec[i] = r.number(); a.flag[i] = r.byte(); a.len[i] = r.number();
    a.at[i] = pts.length / 2;
    x = a.nx[last]; y = a.ny[last];
    pts.push(x, y);
    for (j = r.number(); j > 0; j--) { x += r.signed(); y += r.signed(); pts.push(x, y); }
    pts.push(a.nx[a.v[i]], a.ny[a.v[i]]);
  }
  a.at[E] = pts.length / 2;
  a.spans = spread(d.spans || []);
  a.pts = Int32Array.from(pts);
  return a;
}

// Stretches of other land inside a road, whose flag holds only the land of most of it: Map(edge: [[kind, from, to], ...]), metres along it as its points run
function spread(list) { var out = new Map(); list.forEach(function (s) { if (!out.has(s[0])) out.set(s[0], []); out.get(s[0]).push(s.slice(1)); }); return out; }

// ---- What the records say
var MONTHS = ['jan', 'feb', 'mar', 'apr', 'may', 'jun', 'jul', 'aug', 'sep', 'oct', 'nov', 'dec'];
function within(a, b, d) { return a <= b ? d >= a && d <= b : d >= a || d <= b; }
function shutIn(a, b, d) { return within(a, b === 228 ? 229 : b, d); }      // a closure to February 28 is one to the end of the month: it holds on February 29 too. Only for closures: this opens nothing
// These records give closed days. Keep the end of February closed in a leap year.
function openOn(dates, d, closed) {
  return (dates || '').split(',').some(function (s) {
    return s.length === 11 && (closed ? shutIn : within)(+s.slice(0, 2) * 100 + +s.slice(3, 5), +s.slice(6, 8) * 100 + +s.slice(9, 11), d);
  });
}
var KEYS = { car: ['motorcar', 'motor_vehicle', 'vehicle', 'access'], utv: ['ohv', 'motor_vehicle', 'vehicle', 'access'], atv: ['atv', 'ohv', 'motor_vehicle', 'vehicle', 'access'],
  motorcycle: ['motorcycle', 'ohv', 'motor_vehicle', 'vehicle', 'access'], bicycle: ['bicycle', 'vehicle', 'access'], foot: ['foot', 'access'] };
var OWN = { car: ['motorcar'], utv: ['ohv', 'motor_vehicle'], atv: ['atv', 'ohv', 'motor_vehicle'], motorcycle: ['motorcycle', 'ohv', 'motor_vehicle'], bicycle: ['bicycle'], foot: ['foot'] };
var YES = /^(yes|designated|desginated|permissive|official|destination|public|permit|dismount|50.*)$/;
var DAYS = [31, 29, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31];
function dated(c, d) {                 // "no @ (Nov-May)": its word on this day (v), and whether a part of it could not be read (odd)
  var out = { v: '', odd: false, lost: false }, word = '', refused = '', rest = false, hours = [];      // lost: odd, and not only for an hour, a weekday or an exception beside dates that were read
  c.split(/;\s*(?![^(]*\))/).forEach(function (part) {
    var m = /^\s*(\w+)\s*@\s*\(?\s*([A-Za-z]{3})\w*(?:\s+(\d+))?\s*-\s*([A-Za-z]{3})\w*(?:\s+(\d+))?\s*\)?\s*$/.exec(part);
    var a = m && MONTHS.indexOf(m[2].toLowerCase()), b = m && MONTHS.indexOf(m[4].toLowerCase());
    if (m && a >= 0 && b >= 0 && day(m[3], a) && day(m[5], b)) { word = m[1].toLowerCase(); if ((YES.test(word) ? within : shutIn)((a + 1) * 100 + (+m[3] || 1), (b + 1) * 100 + (+m[5] || 31), d)) out.v = word; return; }
    // Written another way: "22 Oct - 15 Jun", "Oct 14th - May 31st", "(1 Jan-15 Mar; 12 Nov-31 Dec)", "March to July". Only a word that restricts ("no", "private",
    // "agricultural" ...) is taken from these, so that none of them can open a road. Days that cannot be read refuse: "Jun 39", "Dec 1 - spring", a year that is not over.
    // Widths and "snow" name no days: they are left as not read, and the trip says so.
    m = /^\s*(?:(\w+)\s*@)?\s*\(?(.*?)\)?\s*$/.exec(part);
    if (m && m[1]) word = m[1].toLowerCase(); else out.odd = out.lost = true;               // dates with no word of their own: taken as the word before, and still said to be unsure
    if (!m || !word || YES.test(word) || word === 'opening_hours') { out.odd = out.lost = true; return; }
    m[2].split(';').forEach(function (rule) {
      // Hours, weekdays and exceptions: which of them holds on the way is not known, so the dates beside them count all day long. Without any date nothing is refused
      // "May Mo[-1]", the last Monday of May: the week that day falls in
      var given = rule.replace(NTH, function (all, before, name, n, after) {
        var m = monthOf(name), a = n > 0 ? Math.min(7 * n - 6, 25) : DAYS[m] - 6, b = Math.min(a + 6, DAYS[m]);
        return m < 0 || n < -1 || n > 5 ? all : before + name + ' ' + (before ? b : after ? a : a + '-' + b);      // the beginning or the end of a span: the widest reading
      });
      var days = given.replace(/\b(except|unless)\b.*$/i, ' ').replace(/\b(and|with|if)\b(.*)$/i, function (all, and, tail) { return DAYWORD.test(tail) ? ' ' + tail : ' '; }).replace(REST, ' ').replace(/\(\s*\)/g, ' ').replace(/\s*[,:]\s*(?=,|$)/g, '').trim(), timed = false;
      if (days !== rule.trim()) { if (!DAYWORD.test(days) && !/\d/.test(days) || /^\W*$/.test(days)) { out.odd = out.lost = true; return; } rule = days; rest = true; timed = !/\b(except|unless)\b/i.test(given); }
      var month = '', weeks = /^\W*week (\d+)\s*-\s*(\d+)\W*$/i.exec(rule);
      if (/\b(19|20)\d\d\b/.test(rule)) { out.odd = out.lost = true; if (!rule.replace(/(\d),\s*(\d{4})(?!\s+[a-z])/gi, '$1 $2').split(',').every(past)) refused = word; return; }      // one time, not every year
      if (/^\W*winter\W*$/i.test(rule)) { out.odd = out.lost = true; if (within(1201, 331, d)) out.v = word; return; }      // the same months as for a road with "Closed in winter" in its name
      if (weeks) { out.odd = out.lost = true; if (inWeeks(+weeks[1], +weeks[2], d)) out.v = word; return; }      // a week begins on another date each year: the widest reading
      rule.split(',').forEach(function (text) {
        var s = span(text, month), m = /[a-z]{3,9}(?=[^a-z]*$)/i.exec(text);
        if (m) month = m[0];
        if (!s) { out.odd = out.lost = true; if (DAYWORD.test(text) || DAYWORD.test(rule) && /\d/.test(text)) refused = word; } else { if (timed) hours.push([s, word]); else if (shutIn(s[0], s[1], d)) out.v = word; }
      });
    });
  });
  // Hours by summer and by winter that together fill the year are a closure by night, not a season: said, as any other rule with hours only
  if (hours.length && !DAYS.every(function (n, m) { for (var x = 1; x <= n; x++) if (!hours.some(function (h) { return shutIn(h[0][0], h[0][1], (m + 1) * 100 + x); })) return false; return true; })) hours.forEach(function (h) { if (shutIn(h[0][0], h[0][1], d)) out.v = h[1]; });
  else if (hours.length) out.lost = true;
  if (rest) out.odd = true;
  if (refused) out.v = refused;
  return out;
}
var WEEKDAY = '(?:mo|tu|we|th|fr|sa|su|ph|sh|mon|tue|wed|thu|fri|sat|sun|monday|tuesday|wednesday|thursday|friday|saturday|sunday)', CLOCK = '(?:\\d{1,2}:\\d\\d(?:\\s*[ap]\\.?m\\b\\.?)?|\\d{1,2}\\s*[ap]\\.?m\\b\\.?|sunrise|sunset|dawn|dusk)';
var NTH = new RegExp('(-\\s*|\\b)([a-z]{3,9})\\.?\\s+' + WEEKDAY + '\\[(-?\\d)\\](?=(\\s*-)?)', 'gi'), REST = new RegExp(CLOCK + '(?:\\s*(?:-|\u2013|to)\\s*' + CLOCK + ')?\\+?|\\b24/7\\b|\\b' + WEEKDAY + '\\b(?:\\s*[-\u2013,]\\s*' + WEEKDAY + '\\b)*', 'gi');
var DAYWORD = /\b(jan|feb|mar|apr|may|mai|jun|jul|aug|sep|oct|okt|nov|dec|dez)[a-z]*\b|\b(spring|summer|autumn|fall|winter|season)\b|\b\d{1,2}[/.]\d{1,2}\.?\s*(-|\u2013|to)\s*\d{1,2}[/.]\d/i;
function day(x, month) { return x === undefined || +x > 0 && +x <= DAYS[month]; }
// Is this day (month * 100 + day) in weeks a to b of some year? An ISO week begins on another date each year, week 1 as early as December 29,
// and after February the dates of a leap year are one day behind: the widest reading of both. "48-03" runs over New Year, "01-52" is the whole year.
function inWeeks(a, b, d) {
  return [2023, 2024].some(function (y) {
    var n = (Date.UTC(y, Math.floor(d / 100) - 1, d % 100) - Date.UTC(y, 0, 0)) / 864e5;
    return [n - 365, n, n + 365].some(function (x) { return x >= 7 * a - 9 && x <= 7 * b + 3 + (b < a ? 366 : 0); });
  });
}
function past(rule) {                  // "2018 Sep 04-2018 Oct 15", "May 2026-Oct 2026", "2026-02-26 to 2026-06-03": is its last day over? Not sure: no
  var find = /(\d{4})-(\d\d)-(\d\d)|(\d{4})\s+([a-z]{3,9})\.?(?:\s+(\d{1,2})(?!\d))?|([a-z]{3,9})\.?\s+(?:(\d{1,2}),?\s+)?(\d{4})/gi, m, last = null, end = 0;
  rule = rule.replace(/[[\]]/g, '');
  while ((m = find.exec(rule))) { last = m; end = find.lastIndex; }
  if (!last || /[a-z0-9+]/i.test(rule.slice(end))) return false;
  var y = last[1] || last[4] || last[9], n = last[1] ? last[2] - 1 : monthOf(last[5] || last[7]), dd = +(last[1] ? last[3] : last[4] ? last[6] : last[8]) || 0;
  return n >= 0 && n < 12 && Date.now() > Date.UTC(+y, dd ? n : n + 1, dd ? dd + 2 : 2);      // a day later than UTC's: it is over in every time zone
}
function monthOf(w) { w = w.toLowerCase(); w = { mai: 'may', okt: 'october', dez: 'december' }[w] || w; return FULL.findIndex(function (f) { return f.indexOf(w) === 0 || w === 'sept' && f === 'september'; }); }
function span(text, month) {           // [first, last] of "22 Oct - Jun 15", "Dec" or "May 1st", as 1022 and 615, or null
  var days = /^(\d{1,2})\s*[-\u2013]\s*(\d{1,2})$/.exec(text.trim());
  if (days && month) text = month + ' ' + days[1] + ' - ' + month + ' ' + days[2];              // "Dec 31-Jan 2, 5-10"
  text = text.replace(/^\s*([a-z]{3,9})\.?\s+(\d{1,2})\s*[-\u2013]\s*(\d{1,2})\s*$/i, '$1 $2 - $1 $3');      // "Jan 5-10"
  var ends = text.trim().split(/\s*[-\u2013]\s*|\s+to\s+/i).map(function (t) {
    var m = /^(?:(\d{1,2})(?:st|nd|rd|th)?\s+)?([a-z]{3,9})\.?(?:\s+(\d{1,2})(?:st|nd|rd|th)?)?$/i.exec(t), n = m && monthOf(m[2]);
    var day = m && (m[1] || m[3]);
    return !m || n < 0 || m[1] && m[3] || day && (+day < 1 || +day > DAYS[n]) ? null : [(n + 1) * 100, +day || 0];
  });
  if (ends.length > 2 || !ends.every(Boolean)) return null;
  var last = ends[ends.length - 1];
  return [ends[0][0] + (ends[0][1] || 1), last[0] + (last[1] || 31)];
}
var FULL = ['january', 'february', 'march', 'april', 'may', 'june', 'july', 'august', 'september', 'october', 'november', 'december'];
// 1 yes, -1 no, 0 nothing recorded; own: the tag names this kind of vehicle; odd: a limit by date or hour these lines cannot read
function access(t, kind, d) {
  var out = { say: 0, own: false, odd: '', lost: false, permit: false };
  KEYS[kind].some(function (k) {
    var v = t[k], c = t[k + ':conditional'];
    var now = c ? dated(c, d) : { v: '', odd: false };
    if (now.odd) out.odd = c;
    if (now.lost) out.lost = true;
    if (now.v) v = now.v;
    // A dated "no" on a broader word ("foot=designated" and "access:conditional=no @ (Nov 1-May 15)" on one trail; "vehicle=permit" on Trail Ridge Road): on
    // those days it holds even if a narrower word has dates of its own. A broader permission cannot cancel a closure.
    var no = false;
    if (v && v !== 'unknown') KEYS[kind].slice(KEYS[kind].indexOf(k) + 1).some(function (more) {
      var rule = t[more + ':conditional'], said = rule ? dated(rule, d) : null;
      if (!said) return false;
      if (said.odd) out.odd = rule;
      if (said.lost) out.lost = true;
      no = !!said.v && !said.v.split(/[;,|]\s*/).some(function (w) { return YES.test(w); });
      return no;
    });
    if (no) v = 'no';
    if (!v || v === 'unknown') return false;
    var some = v.split(/[;,|]\s*/).filter(function (w) { return YES.test(w); });
    out.say = some.length ? 1 : -1;
    out.permit = v === 'permit'; out.official = some.length > 0 && some.every(function (w) { return w === 'official'; }); out.leave = some.length > 0 && some.every(function (w) { return w === 'permissive'; }); out.ends = v === 'destination';
    out.own = OWN[kind].indexOf(k) >= 0;
    out.plain = !c && !no && v === 'no' && /^(motor_vehicle|vehicle|access)$/.test(k);      // a "no" for everything on wheels, without dates
    return true;
  });
  return out;
}
// Closed to side-by-sides, or to these and ATVs: by the way's name, or by OpenStreetMap's "utv" and "side_by_side", which say nothing about ATVs (no_utv() in tools/build_routes.py)
function utvDays(t, kind, d) {
  var a = kind === 'utv' && t['utv:conditional'] ? access({ motor_vehicle: 'yes', 'motor_vehicle:conditional': t['utv:conditional'] }, 'utv', d) : { say: 0, odd: '' };
  if (a.lost) a.say = -1;              // the "yes" is ours: days that cannot be read ("private @ (November to May)") keep it closed all year
  return a;
}
function shutTo(t, kind, d) {
  if (t.noatv && (kind === 'utv' || kind === 'atv' && t.noatv !== 'utv')) return true;
  return utvDays(t, kind, d).say < 0;
}
var PATH = /^(path|footway|bridleway|cycleway|steps)$/, BIG = /^(motorway|trunk|primary|secondary|tertiary)/, MOTOR = { car: 1, utv: 1, atv: 1, motorcycle: 1 };
// What a stretch is said to be. The words for each are in js/plan.js.
var F = { norec: 1, highway: 2, ground: 4, near: 8, season: 16, permit: 32, fourwd: 64, rough: 128, width: 256, tribal: 512, military: 1024, listed: 2048, narrow: 4096,
  mountain: 8192, alpine: 16384, unsigned: 32768, reserve: 65536,      // these four: Switzerland
  unlisted: 131072, wide: 262144, clear: 524288,                        // every flag has a bit of its own: say needs 32 of them
  doubt: 1048576, cross: 2097152,
  official: 4194304, offseason: 8388608, climb: 16777216, unread: 33554432, called: 67108864 };                    // doubt: listed by its agency, but Idaho Parks' record shuts this vehicle out; cross: a BLM route on land that BLM's list does not cover; official: on the list of the agency that runs the trail (OFFICIAL in tools/build_routes.py); offseason: along a state's trail on a day it is closed; unread: its record has a limit that nobody can read for this vehicle
F.limit = F.tribal; F.ends = F.listed;             // two that mean nothing there: a limit on traffic, and a road only for those who live on it or visit

// Speeds in km/h, for a car or truck: the published table of OSRM, a widely used open route finder (profiles/car.lua, read
// 25 Dec 2026), by road class, surface, track grade and smoothness; the slowest of the four holds. It has no figure for a
// track without a grade: 20, that of its worst grade.
var SPEED = { motorway: 90, motorway_link: 45, trunk: 85, trunk_link: 40, primary: 65, primary_link: 30, secondary: 55, secondary_link: 25, tertiary: 40, tertiary_link: 20,
  unclassified: 25, residential: 25, living_street: 10, service: 15, road: 20, track: 20 };
var SLOWEST = { surface: { gravel: 40, dirt: 40, rough: 20 }, tracktype: { grade1: 60, grade2: 40, grade3: 30, grade4: 25, grade5: 20 },
  smoothness: { intermediate: 80, bad: 40, very_bad: 20, horrible: 10, very_horrible: 5 } };
function speed(cls, t) {
  var s = cls === 'track' && t.tracktype ? 60 : t.kmh ? t.kmh * 0.8 : SPEED[cls] || 10;      // OSRM too takes four fifths of a posted limit; links keep their own figure below
  if (t.kmh && /_link$/.test(cls)) s = Math.min(s, SPEED[cls]);
  Object.keys(SLOWEST).forEach(function (k) { s = Math.min(s, SLOWEST[k][t[k]] || 999); });
  return s;
}
// How much longer than it is a road may feel, so that a rider is sent along tracks and not the highway, and a walker along trails
function weight(cls, t, kind) {
  var big = /^trunk/.test(cls) ? 4 : /^primary/.test(cls) ? 3 : /^secondary/.test(cls) ? 2.2 : /^tertiary/.test(cls) ? 1.6 : /^motorway/.test(cls) ? 6 : 0;
  if (kind === 'foot') return big ? 1 + big / 2 : PATH.test(cls) ? 1 : cls === 'track' ? 1.1 : 1.3;
  if (kind === 'bicycle') return big ? 0.8 + big / 4 : cls === 'path' ? 1.3 : /steps|footway/.test(cls) ? 2 : t.surface === 'rough' ? 1.5 : 1;
  return big || (cls === 'track' || PATH.test(cls) ? 1 : t.surface === 'paved' ? 1.4 : 1.15);
}
var NODATES = 'the Forest Service lists a route here as open only part of the year, but the dates are not in the record: ask the ranger district';
// Switzerland: cars, bicycles and walkers only. The classes on the signs come from swisstopo (rec: 1 hiking, 2 mountain, 3 alpine, 4 via ferrata),
// the difficulty (sac, 1 to 6) and the rest from OpenStreetMap. A forest road is closed to motor vehicles by federal law (Forest Act, article 15),
// and the records do not say which tracks are in a forest: so a car gets a track only where the record says yes.
function judgeSwiss(row, rec, flag, kind, d) {
  var cls = row[0], t = row[1], path = PATH.test(cls), a = access(t, kind, d), sure = !(flag & 16), say = 0, foot = kind === 'foot';
  var sign = rec ? rec[1] : 0, shut = rec ? rec[2] : 0, hard = sure || path ? sign : 0;      // a path beside an alpine trail may be that trail: the warning stays
  if (MOTOR[kind] && kind !== 'car' || a.say < 0) return null;
  if (kind !== 'car' && (/^motorway/.test(cls) || t.motorroad)) return null;
  if (shut === 3) { if (sure || path) return null; say |= F.near; }
  if (sign === 4 && (path || sure) || t.sac > 4) return null;                         // a climbing route is no way to send anybody
  if (kind === 'car') {
    if ((path || cls === 'track') && !(a.say > 0 && (a.own || !path && /^(yes|designated|permissive|destination|permit)$/.test(t.motor_vehicle || t.vehicle || '')))) return null;      // "access=yes" says nothing about cars
    if (t.inches && t.inches < 87) return null;              // 2.2 m, with the mirrors
    if (shut === 1) { if (sure) return null; say |= F.near; }
    if (/horrible|impassable/.test(t.smoothness || '')) return null;
    if (t['4wd_only']) say |= F.fourwd;
    if (shut === 2) say |= F.limit;
    if (a.ends) say |= F.ends;
    if ((cls === 'service' || shut === 2 && !BIG.test(cls)) && a.say <= 0) say |= F.norec;
  } else if (kind === 'bicycle') {
    if (t.bicycle === 'dismount') return null;                 // a rider would have to walk
    if (hard > 2 || t.sac > 3) return null;                    // alpine ground, also where the record allows bicycles
    if (hard === 2 || t.sac > 1) say |= F.mountain;
    if (/^(footway|steps|bridleway)$/.test(cls) && !a.own || t.smoothness === 'impassable') return null;
    if (path && cls !== 'cycleway' && !a.own) { if (hard > 1 || t.sac > 1) return null; say |= F.norec; }      // hiking trails are not made for bicycles
    if (shut === 1 && !a.own) say |= F.norec;
  } else {
    if (hard === 3 || t.sac === 4) say |= F.alpine;
    else if (hard === 2 || t.sac > 1) say |= F.mountain;
    else if (cls === 'path' && !sign && !t.sac) say |= F.unsigned;
  }
  if (a.odd || t.seasonal) say |= F.season;
  if (a.permit) say |= F.permit;
  if (flag & 3 && (foot || kind === 'bicycle')) say |= F.reserve;
  var kmh = speed(cls, t), cost = kind === 'car' ? 20 / kmh : weight(cls, t, kind);
  if (foot && hard === 1) cost *= 0.9;                       // the signed way first
  if (say & F.alpine) cost *= 6;                             // only where nothing else gets there
  if (t.sac === 3) cost *= 1.5;
  if (say & F.unsigned) cost *= 1.25;
  if (say & F.near) cost *= 6;
  if (a.ends) cost *= 4;
  if (say & F.norec) cost *= shut === 2 ? 4 : 1.25;
  if (t.oneway && !foot && !(kind === 'bicycle' && t.bikes_both_ways)) return { cost: cost, kmh: kmh, say: say, only: t.oneway === '-1' ? -1 : 1 };
  return { cost: cost, kmh: kmh, say: say, only: 0 };
}
// Is a record about this very road? Highways have short pieces beside a picnic loop or a closed side road, which must not close the highway:
// the two share a word of their names, or a number, or the road has a Forest Service number and the record is of its road list.
var COMMON = /^(road|roads|highway|forest|national|development|service|scenic|byway|loop|route|trail|street|avenue|drive|lane|north|south|east|west|river|creek|county|state|main|park|canyon|lake|mountain|parking|campground)$/;
function sameRoad(name, rec) {
  var words = function (s) { return String(s || '').toLowerCase().split(/[^a-z0-9]+/).filter(function (w) { return (w.length > 3 || /\d\d/.test(w)) && !COMMON.test(w); }); }, a = words(name), own = String(rec[1] || '').toLowerCase();
  // OpenStreetMap often has only the last three digits (NF 350 is 5450350), or the main number: as same_road() in tools/build_routes.py
  var no = /^\d{4,7}/.exec(own), nos = String(name).match(/\b(?:NF|NFD|FS|FR|FSR|USFS|Road)[ -]*#?\d{3,7}\b/gi) || [];
  if (no && nos.some(function (n) { n = /\d+$/.exec(n)[0]; return no[0].slice(-n.length) === n || no[0].indexOf(n) === 0 || no[0].replace(/0+$/, '') === n.replace(/0+$/, ''); })) return true;
  return (own.length > 3 && String(name).toLowerCase().indexOf(own) >= 0) || (rec[0] === 'R' && /\b(NF|NFD|FS|FR|FSR|USFS|Forest (Service )?Road|Development Road)[ -]*#?\d/i.test(name)) || words(rec[1]).some(function (w) { return a.indexOf(w) >= 0; });
}
// The fields of a Forest Service record ("R", "T"), in the order of mvum_record() in tools/build_routes.py. Empty ones at the end are left out.
var FIELDS = ['kind', 'name', 'symbol', 'car', 'motorcycle', 'atv', 'park', 'jeep', 'wide', 'undated', 'bars', 'state_trail', 'state_off', 'second'];
function field(rec, name) { return rec[FIELDS.indexOf(name)] || ''; }
// same: false when a record on a main road is about another road beside it (sameRoad), which is only worth a warning
var USES = LISTS.uses;
// days: every day the trip counts for (two around midnight near a time zone). A record is weighed once for all of them, by verdict() in js/vehicles.js; d is the day for OpenStreetMap's own tags.
var memo = new WeakMap();
function weigh(rec, kind, days, ontario) {      // ontario: whose list it is, for atvTrail() in js/vehicles.js
  var had = memo.get(rec), key = kind + days + (ontario ? 'ON' : '');
  if (!had || had.old !== rec.old) memo.set(rec, had = Object.assign(LISTS.record(rec, field), { old: rec.old, said: {} }));
  return had.said[key] || (had.said[key] = LISTS.verdict(had.layer, ontario && rec[0] === 'B' ? Object.assign({ src: 'ONT' }, had.p) : had.p, kind, days));
}
function judge(row, rec, flag, kind, d, same, days) {          // null: leave it out. Else what a metre costs, how fast, and what to say about it
  if (row[2] === 'CH') return judgeSwiss(row, rec, flag, kind, d);
  // Ontario: a trail record on an ordinary road it shares says nothing about cars and motorcycles there; on a track or path it stands, season too. Parks (4 there: no wilderness on record) are
  // not Crown land: an off-highway vehicle gets a trail or track in one only where its use is on record.
  var ontario = row[2] === 'ON', park = ontario && flag & 4;
  if (ontario) {
    if (park) flag &= ~4;
    if (rec && rec[0] === 'B' && kind !== 'atv' && !PATH.test(row[0]) && row[0] !== 'track') rec = null;
  }
  var cls = row[0], t = row[1], path = PATH.test(cls), motor = MOTOR[kind], ohv = motor && kind !== 'car', a = access(t, kind, d), say = 0, sure = !(flag & 16), listed = false, doubt = false, tight = false, cross = false, land = flag & 3, big = /^(motorway|trunk|primary|secondary)/.test(cls), beside = false, r = rec && kind !== 'foot' && /^[BRT]$/.test(rec[0]) ? weigh(rec, kind, days || d, ontario) : null, why = r ? r.why : {};
  // The list of the agency that runs the trail beats OpenStreetMap for the vehicles it names. Dates, a gate, a word for this one machine and a "closed" in the name still win.
  var list = rec && rec[0] === 'A' && sure && (path || cls === 'track') ? rec : null, onList = !!list && motor && USES[kind].indexOf(list[2]) >= 0;
  if (rec && rec[0] === 'A') rec = null;
  // A state's list with a real limit of 50 inches: the trail itself is left out for a UTV, a track that it follows is used last, and said.
  if (rec && kind === 'utv' && (rec[0] === 'N' && rec[3] === '50' || rec[0] === 'B' && rec[4] === '50') && !big && (path || cls === 'track')) {
    if (path && sure) return null;
    say |= F.width;
    why.ask = true;
  }
  // A state's trail on a day it is closed: a path that is the trail is left out. A road or track that the trail follows may be open all the same: said, and used last. Highways and streets for cars say nothing.
  if (rec && rec[0] === 'N') {
    if (motor && !big && openOn(rec[2], d, true) && (ohv || path || cls === 'track')) {
      if (path && sure) return null;
      say |= F.offseason;
    }
    rec = null;
  }
  if (list) {
    if (ohv && !onList && path) return null;         // the list has the trail for other machines
    // Each word is read by itself here: "atv=yes" must not hide a winter closure for all motor vehicles, nor "motor_vehicle=no" that the ground is private
    if (onList && KEYS[kind].some(function (k) {
      var one = {};
      if (t[k + ':conditional']) one[k + ':conditional'] = t[k + ':conditional'];
      return access(one, kind, d).say < 0 || a.say < 0 && t[k] === 'private';
    })) return null;
    if (onList && a.say < 0 && a.plain) a = { say: 0, own: false, odd: a.odd, permit: false };
    say |= F.official;
  }
  // "permissive" says that the owner lets people in, on private ground. In Ontario that is no leave for a machine by itself: an off-highway vehicle needs an agency's record, and a car is told that there is none
  // "official" may mean official vehicles only: the same, on any ground
  var leave = ontario && motor && (a.leave && land !== 1 || a.official);
  if (leave) a = { say: 0, own: false, odd: a.odd, permit: false };
  if (a.say < 0) return null;
  if (/^motorway/.test(cls) && kind !== 'car' && !a.own) return null;
  if (rec && rec[0] === 'C') {                       // closed on these days to motor vehicles and bicycles; otherwise as if there were no record
    if (kind !== 'foot' && openOn(rec[2], d, true)) { if (sure || path) return null; say |= F.near; }
    rec = null;
  }
  if (rec && rec[0] === 'X' && rec[2] === 'all' && (path || cls === 'track' || kind === 'bicycle' && !big)) {
    if (sure && same !== false) return null;
    // The closed trail may be beside this way. Keep the warning for every kind of travel.
    say |= F.near;
  }
  // On a highway a record of a trail that runs along it says nothing about the highway.
  if (motor && rec && !(big && (rec[0] === 'T' || rec[0] === 'O' || rec[0] === 'B' && !/^(road|open)$/.test(rec[2])))) {
    var shut = false;
    if (rec[0] === 'X') shut = true;
    else if (rec[0] === 'O') say |= F.unlisted;        // ground where motors may use only the routes on BLM's list, and this one is not on it
    else {
      var fits = sure && (rec[0] === 'B' || same !== false);
      shut = r.v === 'closed' || r.v === 'no';
      listed = r.v === 'listed';
      tight = r.v === 'limited' && why.width && !why.unread;      // listed for UTVs, and one over 50 inches may not fit: used and said, also where the map calls it a path
      doubt = r.v === 'doubt' || r.v === 'limited' && !tight && !why.unlisted;      // not settled by the record: used last, and said
      cross = !shut && rec[0] === 'B' && rec.indexOf('land', 4) > 0;      // BLM's list has the route, and here it crosses land that the list does not cover
      if (!shut && fits) {
        if (why.width || why.ask) say |= F.width;
        if (why.unread && !big) say |= F.unread;       // a limit nobody can read: said in its own words
        if (why.wide) say |= F.wide;
        if (why.clear && listed) say |= F.clear;       // for jeeps; the record does not list low cars
        if (why.nodates) say |= F.season;              // seasonal, and no dates: said with NODATES
        if (why.season && !big) say |= F.offseason;    // the state's trail on this route is closed that day
        if (why.name && !big) say |= F.called;         // its own name says closed that day, its record lists it
        if (why.bars && !big) say |= F.doubt;          // Idaho Parks' "no" beats a listed "yes" (bars() in tools/build_routes.py)
      }
      if (why.ask && !sure && !big && same !== false) say |= F.width;      // an ATV trail along a part of this road
      if (!shut && !sure && !big && same !== false) {  // the record is only beside this road, or on a part of it: its limit is said all the same, and the road used last
        if (why.unread) say |= F.unread;
      }
      if (rec[0] !== 'B' && !shut && sure) {
        // The permit the record names ("park", tools/fetch_mvum.py; its words are PARKS in js/map.js). A car or truck with a plate needs one on South Dakota's trails only.
        if (/^blackhills/.test(rec[6]) && (kind !== 'car' || rec[0] === 'T' && rec[6] !== 'blackhillswy')) say |= F.permit;
        if (kind === 'utv' && /\/62$/.test(rec[2])) say |= F.narrow;                     // Black Hills: 62 inches wide or less
      }
    }
    beside = same === false && (big || rec[0] === 'X' && cls === 'tertiary');
    if (shut && sure && !beside) return null;
    if (shut) say |= F.near;
    if (cross && sure && !big) { listed = doubt = false; say |= F.cross; } else cross = false;
    if (!sure || big) listed = doubt = false;          // a highway keeps its own warning for off-highway vehicles
  }
  // Bicycles: foot and horse only by Idaho Parks, closed to all use that day, closed by its name, or by Badin Lake's order. A planner file from before 28 Dec 2026 does not say if a trail
  // without motors is closed to bicycles too: used last, and said, until the square is built again.
  if (kind === 'bicycle' && r && !big) {
    if (r.v === 'closed' && (sure || path && why.order)) return null;
    if (why.old && sure) say |= F.unread;
  }
  if (t.winter && kind !== 'foot' && [].concat(days || d).some(function (n) { return LISTS.inDates(t.winter === 'closed' ? '12/01-03/31' : t.winter, n); })) {      // "(Closed in Winter)" or "(Closed May 1 - October 31)" in its name: closed, but where an agency's record lists it for the day the two disagree
    if (listed) { listed = false; doubt = true; say = say & ~F.clear | F.called; } else if (!(say & F.called)) return null;
  }
  if (shutTo(t, kind, d)) return null;
  if (kind === 'car' && path && !(a.say > 0 && a.own) && !((listed || say & F.called) && (rec[0] === 'R' || rec[0] === 'T') || (listed || doubt || tight || cross) && rec[2] === 'All vehicles')) return null;
  if (leave && ohv && !listed) return null;
  if (ohv && path && !(a.say > 0 && a.own) && !listed && !doubt && !tight && !onList && !(cross && r.v !== 'none')) return null;
  if (kind === 'bicycle' && /^(footway|steps|bridleway)$/.test(cls) && !a.own) return null;
  if (kind !== 'foot' && flag & 4 && (path || cls === 'track')) return null;            // wilderness: no motors and no bicycles
  if (motor && t.inches) {
    if (kind === 'car' && t.inches < 70 || kind === 'utv' && t.inches < 56 || kind === 'atv' && t.inches < 40 && !a.own) return null;
  } else if (kind === 'utv' && path && !listed && !onList) say |= F.width;
  if (kind !== 'foot' && t.smoothness === 'impassable') return null;
  if (kind === 'car' && /horrible/.test(t.smoothness || '')) say |= F.rough;
  if (kind === 'car' && t['4wd_only']) say |= F.fourwd;
  if (a.odd || t.seasonal) say |= F.season;
  if (a.permit) say |= F.permit;
  if (land === 2) say |= F.tribal;
  if (land === 3) say |= F.military;
  if (park && !listed && (ohv && (path || /^(track|service)$/.test(cls)) || kind === 'car' && cls === 'track' && a.say <= 0)) return null;
  var minor = path || /^(track|service|road)$/.test(cls), dirt = /^(unclassified|residential)$/.test(cls) && t.surface !== 'paved';
  if (listed) say |= F.listed;
  else if (doubt) say |= say & (F.wide | F.doubt | F.unread | F.called | F.offseason) ? 0 : F.norec;
  else if (a.say <= 0 && !onList && !(say & (F.unlisted | F.doubt | F.unread))) {
    if (ohv ? minor || dirt : kind === 'car' ? minor || dirt && land === 1 : kind === 'bicycle' && cls === 'path') say |= F.norec;
  }
  if (leave && !listed && !doubt && !onList) say |= F.norec;
  if (kind === 'utv' && path && !listed && !doubt && !onList && !(say & (F.unlisted | F.unread))) say |= F.norec;      // "motor_vehicle=yes" on a path speaks of every motor vehicle: that is no record for side-by-sides
  if (ohv && !listed && !(minor || dirt) && !(a.say > 0 && a.own)) say |= F.highway;
  if (!land && (minor || ohv && dirt) && !(a.say > 0) && !onList) say |= F.ground;
  // An OSM motor designation cannot establish access on ground missing
  // from the public record, even when the nearby BLM line is listed.
  if (!land && motor && rec && rec[0] === 'B' && rec[2] === 'open') say |= F.ground;
  var kmh = speed(cls, t), cost = kind === 'car' ? 20 / kmh : weight(cls, t, kind);
  // A grade 5 track can be a short cut but should not beat a maintained
  // road on a small estimated time difference. Do not inflate the ETA.
  if (kind === 'car' && cls === 'track' && t.tracktype === 'grade5') cost *= 1.25;
  if (say & F.near && !beside || say & (F.unlisted | F.doubt | F.offseason | F.unread | F.called) || doubt || why.ask && !big) cost *= 6;          // perhaps closed, or not settled by the record: only where nothing else gets there
  if (a.ends) cost *= 4;                         // for people going to a place on it, not for passing through
  if (say & F.ground) cost *= 1.6;
  if (say & F.norec && !doubt) cost *= 1.25;
  if (say & (F.rough | F.military)) cost *= 1.6;
  if (t.oneway && kind !== 'foot' && !(kind === 'bicycle' && t.bikes_both_ways)) return { cost: cost, kmh: kmh, say: say, only: t.oneway === '-1' ? -1 : 1 };
  return { cost: cost, kmh: kmh, say: say, only: 0 };
}
var WALLS = /^(block|chain|jersey_barrier|log|debris|fence|wall|guard_rail|boulder|ditch|berm|tank_trap)$/;
function stopped(s, kind, d) {        // a gate or barrier that this vehicle cannot pass, by its record
  var a = access(s[2], kind, d);
  if (s[1] === 'ford') return false;
  if (a.say < 0 || shutTo(s[2], kind, d)) return true;
  if (a.say > 0 && a.own) return false;
  if (MOTOR[kind]) return s[2].locked === 'yes' || WALLS.test(s[1]) || /^(stile|turnstile|kissing_gate|cycle_barrier|horse_stile)$/.test(s[1]) || (kind !== 'motorcycle' && s[1] === 'bollard');
  return kind === 'bicycle' && /stile/.test(s[1]);
}

// ---- Closures from layers/permits.json. A place there may have "shut", written by hand from the rule's own words (tools/check_permits.py says what must be in it):
//   name   what is closed, for people           who    "all", "motor", "wheels" (motors and bicycles) or a list of ways to travel
//   way 1  only along the lines in "way"        on     only roads and trails of exactly these names or numbers         in   only inside these boxes
//          "no name" in on: the roads without a name too, only along the lines in "way" or in the boxes of "in" (all of them wholly in the closed ground)
//   not    roads of these names are not meant
//   shape 1  every road inside the place's own outline ("shape"), whatever its name, but not the highways through it: only where the words close all of them to "who"
//   bare   1  with shape: only tracks and paths that no agency has a record of; not along the lines in the place's "clear" (court closure in the West Mojave: BLM's own list closes the rest)
//   out    not inside these boxes: other people's land within a rough outline
//   every 1  with shape: the highways in the outline too, whatever their class
//   spare 1  with shape: the writer has looked at the highways inside, and they stay open. It changes nothing here: tools/check_shut.js fails where an outline holds a highway and the row
//          has neither of the two, nor its name in "not" (which frees small roads of that name too)
//          (what is given must all hold, so that a side road is never taken along)
//   line 1 with "way": the line alone decides, for every road on it, whatever its name. Only where no other road runs along the line
//          Without it, "way" and "on" together also close a piece that keeps to the line (15 m, the same way) and has no name, or the same name in another form ("Volcano Highway",
//          Volcano Road), where no road of the name runs. A quite different name stays free, because a place has one "way" for all its closures, and a trail's line can run on a road:
//          tools/check_shut.js -v lists those, for the row to name
//   days   [first, last]: "2026-11-12" once, "11-10" every year; the first may be "", a missing or empty last one: no end is known
//   late 1 a yearly closure that can go on after its last day (until the road is dry): used last for 93 days after it
//   usual  the day the agency itself says it usually opens: from then on the road is used, with "check first". It ends on September 30 of that year
//   look   our own day to look again, the same as in the rule on the map: from the next day on the road is used last, with "check first". Without it a closure with no end stays closed
//   winter 1  with look: a closure of the winter. From October 1 of that year it is shut again, until somebody has read the page anew
//   unsure why the words do not settle who, where or when: used last, and said
//   opens  { week: [5, 6, 0], also: ["2027-01-18"] }: the days of the week (0 is Sunday) and single days it may open, when the weather allows: unsure then, closed on every other day
//   only   { week: [6, 0], also: ["2027-05-31"] }: it is closed on these days of the week and single days only, within its days
// A closure without an end stays: how long ago it was read opens no road.
var NEARBY = 20, DAY = 864e5, NOROADS = /^(fr|fs|nf|nfd|nfsr|fsr|usfs|forest road|forest service road|forest route)( |(?=\d))/;
// The list as it came. whole: every closure in it can be read. An empty "shut", an entry with only a name, or a place with a "Closed" rule and no word
// about the planner (a copy from before the closures were in it) is a broken list, never "nothing is closed". list: what can be used of it.
function readRules(d, scoped) {
  var whole = !!d && d.v === 1 && Array.isArray(d.hikes) && (scoped || d.hikes.length > 0) && d.count === d.hikes.length, list = [];      // count: a list that lost an entry on the way is not whole
  function box(b) { return Array.isArray(b) && b.length === 4 && b.every(function (x) { return typeof x === 'number' && isFinite(x); }) && b[0] <= b[2] && b[1] <= b[3]; }
  function words(l) { return Array.isArray(l) && l.length > 0 && l.every(function (x) { return typeof x === 'string' && !!x; }); }
  function day(x) { return typeof x === 'string' && /^(\d{4}-\d\d-\d\d|\d\d-(\d\d|sat1|sun1|mon1|tue1))?$/.test(x); }
  function lines(w) { return Array.isArray(w) && w.length > 0 && w.every(function (l) { return Array.isArray(l) && l.length > 1 && l.every(function (p) { return Array.isArray(p) && isFinite(p[0]) && isFinite(p[1]) && typeof p[0] === 'number' && typeof p[1] === 'number'; }); }); }
  function rings(p) { return lines(p) && p.every(function (r) { return r.length > 3; }); }
  function good(s, h) {
    return !!s && typeof s.name === 'string' && !!s.name && (/^(all|motor|wheels)$/.test(s.who) || words(s.who)) && (s.on === undefined || words(s.on)) && (s.not === undefined || words(s.not)) &&
      (s.in === undefined || Array.isArray(s.in) && s.in.length > 0 && s.in.every(box)) && (s.out === undefined || Array.isArray(s.out) && s.out.every(box)) && (!s.way || lines(h.way)) && (!s.shape || Array.isArray(h.shape) && h.shape.length > 0 && h.shape.every(rings)) && !!(s.on || s.in || s.way || s.shape) && !!(s.on || s.unsure || s.shape || s.line) &&
      (s.days === undefined || Array.isArray(s.days) && s.days.length === 2 && s.days.every(day)) && (s.usual === undefined || day(s.usual)) && (s.look === undefined || day(s.look)) && (s.every === undefined || s.every === 1 && !!s.shape) && (s.unsure === undefined || typeof s.unsure === 'string') &&
      (s.winter === undefined || s.winter === 1 && !!s.look) && (s.only === undefined || !!s.only && Array.isArray(s.only.week) && s.only.week.length > 0 && s.only.week.every(function (n) { return n >= 0 && n < 7; }) && (s.only.also === undefined || words(s.only.also))) &&
      (s.opens === undefined || !!s.opens && !!s.unsure && Array.isArray(s.opens.week) && s.opens.week.every(function (n) { return n >= 0 && n < 7; }) && (s.opens.also === undefined || words(s.opens.also))) && (!s.on || !!s.way || !!s.in || !!s.shape || s.on.indexOf('no name') < 0);
  }
  (d && d.v === 1 && Array.isArray(d.hikes) ? d.hikes : []).forEach(function (h, n) {
    if (!h || typeof h !== 'object') { whole = false; return; }
    if (typeof h.id !== 'string' || !h.id) { if (Array.isArray(h.shut)) whole = false; h = Object.assign({}, h, { id: 'place ' + n }); }      // two places must never share a key
    if (typeof h.shut === 'string' && h.shut) return;
    if (h.shut === undefined && Array.isArray(h.rules) && !h.rules.some(function (r) { return r && r[0] === 'Closed'; })) return;
    if (!Array.isArray(h.shut) || !h.shut.length || !box(h.box) || !h.shut.every(function (s) { return good(s, h); })) whole = false;
    if (Array.isArray(h.shut) && box(h.box)) {
      var use = h.shut.filter(function (s) { return good(s, h); });
      if (use.length) list.push(use.length === h.shut.length ? h : Object.assign({}, h, { shut: use }));
    }
  });
  return { whole: whole && (scoped || list.length > 0), list: list };
}
var plain = LISTS.plain;      // names of roads: one way for the map and the planner (js/vehicles.js)
// Every name a road goes by: "Cherry Gap Road (FR 13S77)" is also "FR 13S77" and "13S77"
function calls(name) {
  var out = [];
  LISTS.parts(name).map(plain).forEach(function (x) { if (x) { out.push(x); var y = plain(x.replace(NOROADS, '')); if (y !== x && y) out.push(y); } });
  return out;
}
function whom(s, kind) { return s.who === 'all' || (s.who === 'motor' ? !!MOTOR[kind] : s.who === 'wheels' ? kind !== 'foot' : Array.isArray(s.who) && s.who.indexOf(kind) >= 0); }
// How a closure stands on a day ("2027-01-10"): '' not in force, 'shut', or used last: 'unsure', 'usual' (usually open by then), 'look' (our day to look again is over), 'after' (its end is less than a month ago, so it may have been renewed; or it can go on)
function stands(s, date) {
  if (Array.isArray(date)) {              // two days may count: closed on either is closed
    var all = date.map(function (d) { return stands(s, d); });
    return ['shut', 'unsure', 'after', 'look', 'usual'].filter(function (x) { return all.indexOf(x) >= 0; })[0] || '';
  }
  function among(o) { return o.week.indexOf(new Date(date + 'T00:00:00Z').getUTCDay()) >= 0 || (o.also || []).indexOf(date) >= 0; }
  if (s.only && !among(s.only)) return '';
  var a = (s.days || [])[0] || '', b = (s.days || [])[1] || '', yes = s.unsure && (!s.opens || among(s.opens)) ? 'unsure' : 'shut';
  if (/^\d\d-/.test(a || b)) {
    var fix = function (d, y) {      // as fixed() in js/permits.js
      var w = d.slice(3), one = new Date(Date.UTC(y || +date.slice(0, 4), +d.slice(0, 2) - 1, 1)).getUTCDay();
      return !/^[smt]/.test(w) ? d : d.slice(0, 3) + ('0' + (/^s/.test(w) ? 7 - one + (w === 'sun1') : 1 + (8 - one) % 7 + (w === 'tue1'))).slice(-2);
    }, d = date.slice(5), end = b;
    a = fix(a); b = fix(b);
    if (b === '02-28') b = '02-29';      // the end of February
    if (a <= b ? d >= a && d <= b : d >= a || d <= b) return yes;
    var ended = [0, 1].map(function (n) { var y = +date.slice(0, 4) - n; return Date.parse(y + '-' + fix(end, y)); }).filter(function (t) { return t < Date.parse(date); })[0];
    return s.late && (Date.parse(date) - ended) / DAY <= 93 ? 'after' : '';
  }
  if (a && date < a) return '';
  if (s.usual && date >= s.usual) return date <= s.usual.slice(0, 4) + '-09-30' ? 'usual' : yes;      // until the autumn of that year: next winter it is shut again
  if (s.look && date > s.look) return s.winter && date > s.look.slice(0, 4) + '-09-30' ? yes : 'look';      // a winter closure: shut again from the autumn of that year
  if (b && date > b) return Date.parse(date) - Date.parse(b) < 31 * DAY ? 'after' : '';
  return yes;
}
function sound(s) { return !!s && typeof s === 'object' && typeof s.name === 'string' && !!(s.way || s.on || s.in || s.shape) && (Array.isArray(s.who) || /^(all|motor|wheels)$/.test(s.who)); }
// Is a point (in the network's own units) inside an outline? Its edges are kept by strips of latitude: a long outline costs little for each point
function outline(shape) {
  var STRIP = 200, strips = new Map();
  shape.forEach(function (p) { p.forEach(function (r) {
    for (var i = 1; i < r.length; i++) {
      var l = [r[i - 1][0] * ROUND, r[i - 1][1] * ROUND, r[i][0] * ROUND, r[i][1] * ROUND];
      for (var k = Math.floor(Math.min(l[1], l[3]) / STRIP); k <= Math.floor(Math.max(l[1], l[3]) / STRIP); k++) { if (!strips.has(k)) strips.set(k, []); strips.get(k).push(l); }
    }
  }); });
  return function (x, y) {
    var odd = false;
    (strips.get(Math.floor(y / STRIP)) || []).forEach(function (l) { if ((l[1] > y) !== (l[3] > y) && x < l[0] + (y - l[1]) / (l[3] - l[1]) * (l[2] - l[0])) odd = !odd; });
    return odd;
  };
}
function around(g) {                    // the box around each road: west, south, east, north
  if (g.r4) return g.r4;
  var b = new Int32Array(4 * g.e);
  for (var e = 0; e < g.e; e++) {
    var w = Infinity, s = Infinity, o = -Infinity, n = -Infinity;
    for (var i = g.at[e]; i < g.at[e + 1]; i++) { var x = g.pts[2 * i], y = g.pts[2 * i + 1]; if (x < w) w = x; if (x > o) o = x; if (y < s) s = y; if (y > n) n = y; }
    b[4 * e] = w; b[4 * e + 1] = s; b[4 * e + 2] = o; b[4 * e + 3] = n;
  }
  return (g.r4 = b);
}
// Which roads of this network a closure means: [{ s: the closure, h: its place, edges: [...] }]. Once for each network and list.
function closed(g, list) {
  if (g.closed && g.closedBy === list) return g.closed;
  var names = null, out = [], r4 = around(g);
  (list || []).forEach(function (h) {
    if (!Array.isArray(h.shut) || !g.areas.some(function (a) { return a.box[0] - 0.1 < h.box[2] && a.box[2] + 0.1 > h.box[0] && a.box[1] - 0.1 < h.box[3] && a.box[3] + 0.1 > h.box[1]; })) return;
    h.shut.forEach(function (s, n) {
      if (!sound(s)) return;
      var on = s.on && s.on.map(plain), not = (s.not || []).map(plain), k = Math.cos(h.box[1] * RAD) * 111320 / ROUND, my = MY / ROUND, pad = 0.002, edges = [], lines = [], free = [], cuts = [], theirs = [];
      if ((s.on || s.not) && !names) names = { name: g.names.map(function (n) { return n ? calls(n) : ['no name']; }), rec: g.recs.map(function (r) { return r && /^[RTB]$/.test(r[0]) ? calls(r[1]) : []; }) };
      var box = h.box;
      if (s.bare) pieces(h.clear, lines);        // the open roads that a rough outline takes in
      if (s.way) {                  // the lines in pieces, with room around them
        pieces(h.way, lines);
        var x = [], y = [];
        (h.way || []).forEach(function (w) { w.forEach(function (p) { x.push(p[0]); y.push(p[1]); }); });
        if (!x.length) return;
        box = [Math.min.apply(null, x), Math.min.apply(null, y), Math.max.apply(null, x), Math.max.apply(null, y)];
      } else if (s.in) box = [0, 1, 2, 3].map(function (i) { return (i < 2 ? Math.min : Math.max).apply(null, s.in.map(function (b) { return b[i]; })); });
      function pieces(list, into) { (Array.isArray(list) ? list : []).forEach(function (w) { for (var i = 1; i < w.length; i++) into.push([w[i - 1][0] * ROUND * k, w[i - 1][1] * ROUND * my, w[i][0] * ROUND * k, w[i][1] * ROUND * my]); }); }
      if (!s.way && on && on.indexOf('no name') >= 0) pieces(h.clear, free);      // the open roads at the edge ("clear"): one of them may stand here without its name
      var beside = [];                 // the lines near the road that is looked at
      // dx, dy: the way the road goes there, for a road that has not the name: within 15 m, and going the same way (30 degrees)
      function along(px, py, dx, dy) {
        var X = px * k, Y = py * my, close = dx === undefined ? NEARBY : 15;
        return beside.some(function (l) {
          if (dx !== undefined && !sameWay(l, dx, dy)) return false;
          if (X < Math.min(l[0], l[2]) - NEARBY || X > Math.max(l[0], l[2]) + NEARBY || Y < Math.min(l[1], l[3]) - NEARBY || Y > Math.max(l[1], l[3]) + NEARBY) return false;
          var vx = l[2] - l[0], vy = l[3] - l[1], t = Math.max(0, Math.min(1, ((X - l[0]) * vx + (Y - l[1]) * vy) / (vx * vx + vy * vy || 1)));
          return Math.hypot(l[0] + t * vx - X, l[1] + t * vy - Y) <= close;
        });
      }
      function sameWay(l, dx, dy) { return Math.abs(dx * (l[2] - l[0]) + dy * (l[3] - l[1])) >= 0.866 * Math.hypot(dx, dy) * Math.hypot(l[2] - l[0], l[3] - l[1]); }
      // Does a road that this place names run right here already? Then what lies beside it is something else: a path, a parking lane
      function taken(px, py, dx, dy) {
        var X = px * k, Y = py * my;
        return theirs.some(function (l) {
          var vx = l[2] - l[0], vy = l[3] - l[1], n = vx * vx + vy * vy, t = n ? ((X - l[0]) * vx + (Y - l[1]) * vy) / n : -1;
          return t >= 0 && t <= 1 && Math.hypot(l[0] + t * vx - X, l[1] + t * vy - Y) <= 30 && sameWay(l, dx, dy);
        });
      }
      var held = s.shape ? outline(h.shape) : null;
      var spare = (s.out || []).map(function (b) { return [b[0] * ROUND, b[1] * ROUND, b[2] * ROUND, b[3] * ROUND]; });
      function inside(px, py) { if (spare.some(function (b) { return px >= b[0] && px <= b[2] && py >= b[1] && py <= b[3]; })) return false; return held ? held(px, py) : s.in.some(function (b) { return px >= b[0] * ROUND && px <= b[2] * ROUND && py >= b[1] * ROUND && py <= b[3] * ROUND; }); }
      var W = (box[0] - pad) * ROUND, S = (box[1] - pad) * ROUND, E = (box[2] + pad) * ROUND, N = (box[3] + pad) * ROUND;
      function mineOf(e) {
        // An agency's record may lie beside a road of another name: it names only roads without a name, or of the same name or number
        var own = g.names[g.name[e]], rec = g.recs[g.rec[e]], mine = on || not.length ? names.name[g.name[e]].concat(rec && (!own || sameRoad(own, ['', rec[1]])) ? names.rec[g.rec[e]] : []) : [];
        return mine;
      }
      // more: the second look, at roads along the line that have not the name
      function meant(e, cuts, more) {
        var mine = mineOf(e), strict = more || s.line && s.way;
        if (more) { if (g.names[g.name[e]] && !names.name[g.name[e]].some(function (x) { return on.some(function (o) { return LISTS.alike(o, x); }); })) return false; }
        else if (on && !(s.line && s.way) && !mine.some(function (x) { return on.indexOf(x) >= 0; })) return false;
        if (!on && !s.way && !s.every && BIG.test(g.rows[g.row[e]][0])) return false;        // only a box: not the highways through it
        if (s.bare && (g.recs[g.rec[e]] || !/^(track|path)$/.test(g.rows[g.row[e]][0]))) return false;
        if (not.length && mine.some(function (x) { return not.indexOf(x) >= 0; })) return false;
        var nameless = !!on && !mine.some(function (x) { return x !== 'no name' && on.indexOf(x) >= 0; });
        if (!s.way && !s.in && !held) return true;
        if (s.way || s.bare) {
          var w0 = r4[4 * e] * k - NEARBY, s0 = r4[4 * e + 1] * my - NEARBY, e0 = r4[4 * e + 2] * k + NEARBY, n0 = r4[4 * e + 3] * my + NEARBY;
          beside = lines.filter(function (l) { return Math.min(l[0], l[2]) <= e0 && Math.max(l[0], l[2]) >= w0 && Math.min(l[1], l[3]) <= n0 && Math.max(l[1], l[3]) >= s0; });
          if (s.way && !beside.length) return false;
        }
        // A road counts when most of it lies in the closure: a side road that only begins there does not. Where a road lies in it for a good stretch
        // and out of it for another, it is cut there (cut() below), so that the open part stays open
        var all = 0, hit = 0, runs = [];
        for (var i = g.at[e]; i < g.at[e + 1] - 1; i++) {
          var ax = g.pts[2 * i], ay = g.pts[2 * i + 1], bx = g.pts[2 * i + 2], by = g.pts[2 * i + 3], m = Math.hypot((bx - ax) * k, (by - ay) * my), c = Math.max(1, Math.ceil(m / 2));
          for (var j = 0; j < c; j++) {
            var t = (j + 0.5) / c, px = ax + (bx - ax) * t, py = ay + (by - ay) * t;
            var yes = (!s.in && !held || inside(px, py)) && (!s.bare || !along(px, py)) && (!s.way || (strict ? along(px, py, (bx - ax) * k, (by - ay) * my) && !(more && taken(px, py, (bx - ax) * k, (by - ay) * my)) : along(px, py)));
            if (yes && free.length && nameless) { beside = free; if (along(px, py)) yes = false; }
            if (yes) hit += m / c;
            var was = runs[runs.length - 1];
            if (was && was[0] === yes) was[1] += m / c; else runs.push([yes, m / c]);
          }
          all += m;
        }
        // without the name: a scrap of under 100 m where a side road leaves the closed one is not that road, unless it is all of the piece or most of a short closure
        if (strict && hit < all * 0.8) { runs.forEach(function (r) { if (r[0] && r[1] < scrap) { r[0] = false; hit -= r[1]; } }); runs = runs.reduce(function (out, r) { var l = out[out.length - 1]; if (l && l[0] === r[0]) l[1] += r[1]; else out.push(r); return out; }, []); }
        // a gap of under 100 m in it is only a line drawn beside the road; an open end of under 15 m is part of it. Only where most of the stretch is closed, though:
        // else each closed part is cut out by itself, however short (it must never be left in a longer piece that counts as open)
        var good = [], far = 0, spans = [], left = 0, last = runs.length - 1;
        runs.forEach(function (r, i) {
          var yes = r[0] || i > 0 && i < last && r[1] < 100, l = good[good.length - 1];
          if (l && l[0] === yes) l[1] += r[1]; else good.push([yes, r[1]]);
        });
        good = good.reduce(function (out, r) { var l = out[out.length - 1]; if (l && (l[0] === r[0] || !r[0] && r[1] < 15)) l[1] += r[1]; else if (l && out.length === 1 && !l[0] && l[1] < 15) out[0] = [r[0], l[1] + r[1]]; else out.push(r); return out; }, []);
        good.forEach(function (r) {
          var end = left + r[1], at = 0, own = [], shut = 0;
          runs.forEach(function (x) { var a = Math.max(left, at), b = Math.min(end, at += x[1]); if (b - a > 0.01) { own.push([x[0], b - a]); if (x[0]) shut += b - a; } });
          spans = spans.concat(r[0] && shut < r[1] * 0.5 ? own : [r]);
          left = end;
        });
        spans.forEach(function (r, i) { if (i) cuts.push([e, far / all]); far += r[1]; });
        if (!strict && s.way && nameless && hit < 45) return false;      // where an open road without a name meets or crosses the line, its first metres are not the closed road
        return hit > 0 && hit >= all * (strict ? 0.8 : 0.5);
      }
      var here = [], scrap = Math.min(100, 0.8 * lines.reduce(function (sum, l) { return sum + Math.hypot(l[2] - l[0], l[3] - l[1]); }, 0));
      for (var e = 0; e < g.e; e++) {
        if (r4[4 * e] > E || r4[4 * e + 2] < W || r4[4 * e + 1] > N || r4[4 * e + 3] < S) continue;
        // piece by piece: a long straight one may cross the place with no point of its own in it
        for (var p = g.at[e], q = g.at[e + 1] - 1, near = false; p < q && !near; p++) near = Math.max(g.pts[2 * p], g.pts[2 * p + 2]) >= W && Math.min(g.pts[2 * p], g.pts[2 * p + 2]) <= E && Math.max(g.pts[2 * p + 1], g.pts[2 * p + 3]) >= S && Math.min(g.pts[2 * p + 1], g.pts[2 * p + 3]) <= N;
        if (near) here.push(e);
      }
      here.forEach(function (e) { if (meant(e, cuts)) edges.push(e); });
      if (s.way && on && !s.line) strays(h, s, here, edges, cuts, meant, mineOf, theirs, k, my);
      if (edges.length || cuts.length) out.push({ key: h.id + '/' + n, s: s, h: h, edges: edges, cuts: cuts });
    });
  });
  // The pieces along a closure's line that have not its name (see "line" above readRules)
  function strays(h, s, here, edges, cuts, meant, mineOf, theirs, k, my) {
    var every = new Set(), same = true, first = s.on.join();
    h.shut.forEach(function (x) { (x.on || []).map(plain).forEach(function (n) { every.add(n); }); if (!x.on || x.on.join() !== first) same = false; });
    var known = new Set(edges.concat(cuts.map(function (c) { return c[0]; }))), found = [];
    here.forEach(function (e) {
      if (!known.has(e) && !mineOf(e).some(function (n) { return n !== 'no name' && every.has(n); })) return;
      for (var i = g.at[e]; i < g.at[e + 1] - 1; i++) theirs.push([g.pts[2 * i] * k, g.pts[2 * i + 1] * my, g.pts[2 * i + 2] * k, g.pts[2 * i + 3] * my]);
    });
    here.forEach(function (e) {
      if (known.has(e) || mineOf(e).some(function (n) { return n !== 'no name' && every.has(n); })) return;
      var c = [], whole = meant(e, c, true);
      if (whole || c.length) found.push([e, whole, c]);
    });
    // The lines of a place serve all its closures. Where these name different roads, a piece belongs to the one whose road it goes on from
    var ends = new Set(), grew = !same;
    known.forEach(function (e) { ends.add(g.u[e]).add(g.v[e]); });
    function take(x) { if (x[1]) edges.push(x[0]); x[2].forEach(function (c) { cuts.push(c); }); }
    if (same) return found.forEach(take);
    while (grew) {
      grew = false;
      found = found.filter(function (x) {
        if (!ends.has(g.u[x[0]]) && !ends.has(g.v[x[0]])) return true;
        take(x); grew = true;
        if (x[1] && !x[2].length) ends.add(g.u[x[0]]).add(g.v[x[0]]);
        return false;
      });
    }
  }
  g.closedBy = list; g.worn = null;
  return (g.closed = out);
}
// The same network with a junction wherever a closure begins or ends on a road
function cut(g, list) {
  if (!list || g.cutFor === list) return list ? g.cutNet : g;
  var where = new Map(), more = 0;
  closed(g, list).forEach(function (c) { c.cuts.forEach(function (x) { if (!where.has(x[0])) where.set(x[0], []); where.get(x[0]).push(x[1]); }); });
  where.forEach(function (f, e) {
    f = f.sort(function (a, b) { return a - b; }).filter(function (t, i, all) { return t * g.len[e] > 0.5 && (1 - t) * g.len[e] > 0.5 && (!i || (t - all[i - 1]) * g.len[e] > 0.5); });
    where.set(e, f); more += f.length;
  });
  g.cutFor = list;
  if (!more) return (g.cutNet = g);
  function longer(a, n) { var b = new a.constructor(a.length + n); b.set(a); return b; }
  var n = Object.assign({}, g, { nx: longer(g.nx, more), ny: longer(g.ny, more), u: longer(g.u, more), v: longer(g.v, more), row: longer(g.row, more), name: longer(g.name, more), rec: longer(g.rec, more), flag: longer(g.flag, more),
    len: longer(g.len, more), at: longer(g.at, more), pts: longer(g.pts, more * 4), closed: null, closedBy: null, worn: null, free: null, freest: null, r4: null, spans: new Map() });
  var j = 0, p = 0, node = g.n;
  for (var e = 0; e < g.e; e++) {
    var f = where.get(e) || [], i = g.at[e], end = g.at[e + 1] - 1, k = Math.cos(g.pts[2 * i + 1] / ROUND * RAD) * 111320 / MY, all = 0, done = 0, first = g.u[e], from = 0;
    if (f.length) for (var q = i; q < end; q++) all += Math.hypot((g.pts[2 * q + 2] - g.pts[2 * q]) * k, g.pts[2 * q + 3] - g.pts[2 * q + 1]);
    var put = function (x, y) { n.pts[2 * p] = x; n.pts[2 * p + 1] = y; p++; };
    var piece = function (last, to) { n.u[j] = first; n.v[j] = last; n.row[j] = g.row[e]; n.name[j] = g.name[e]; n.rec[j] = g.rec[e]; n.flag[j] = g.flag[e]; n.len[j] = g.len[e] * (to - from); if (g.spans && g.spans.has(e)) n.spans.set(j, g.spans.get(e).map(function (x) { return [x[0], x[1] - from * g.len[e], x[2] - from * g.len[e]]; })); j++; n.at[j] = p; first = last; from = to; };
    n.at[j] = p;
    put(g.pts[2 * i], g.pts[2 * i + 1]);
    for (var c = 0; i < end; i++) {
      var ax = g.pts[2 * i], ay = g.pts[2 * i + 1], bx = g.pts[2 * i + 2], by = g.pts[2 * i + 3], m = f.length ? Math.hypot((bx - ax) * k, by - ay) : 0;
      while (c < f.length && f[c] * all <= done + m) {
        var t = m ? (f[c] * all - done) / m : 0, x = Math.round(ax + (bx - ax) * t), y = Math.round(ay + (by - ay) * t);
        n.nx[node] = x; n.ny[node] = y;
        put(x, y); piece(node++, f[c++]); put(x, y);
      }
      done += m;
      put(bx, by);
    }
    piece(g.v[e], 1);
  }
  n.n = node; n.e = j;
  meet(n);
  n.cutFor = list;
  return (g.cutNet = n.cutNet = n);
}

// ---- One network from the areas a trip touches. A road that crosses a border is in both files as far as its first point
// past it, so the points beyond an area's own box are the same points in its neighbour's.
function join(list) {
  var N = 0, E = 0, P = 0, outer = new Map(), g = { areas: list, rows: [], recs: [null], names: [], stops: new Map(), spans: new Map() };
  list.forEach(function (a) { N += a.n; E += a.e; P += a.pts.length; });
  g.nx = new Int32Array(N); g.ny = new Int32Array(N); g.u = new Int32Array(E); g.v = new Int32Array(E); g.row = new Uint32Array(E); g.name = new Uint32Array(E); g.rec = new Uint32Array(E);
  g.flag = new Uint8Array(E); g.len = new Float32Array(E); g.at = new Int32Array(E + 1); g.pts = new Int32Array(P);
  function key(x, y) { return (x + 18e6) * 1e7 + y; }
  list.forEach(function (a) {
    for (var i = 0; i < a.n; i++) {
      var x = a.nx[i] / ROUND, y = a.ny[i] / ROUND;
      if (x < a.box[0] || x > a.box[2] || y < a.box[1] || y > a.box[3]) outer.set(key(a.nx[i], a.ny[i]), -1);
    }
  });
  var n0 = 0, e0 = 0, p0 = 0;
  list.forEach(function (a) {
    var to = new Int32Array(a.n), i, had, k, r0 = g.rows.length, c0 = g.recs.length - 1, m0 = g.names.length;
    for (i = 0; i < a.n; i++) {
      g.nx[n0 + i] = a.nx[i]; g.ny[n0 + i] = a.ny[i];
      to[i] = n0 + i;
      k = key(a.nx[i], a.ny[i]);
      had = outer.get(k);
      if (had === -1) outer.set(k, n0 + i); else if (had !== undefined) to[i] = had;
    }
    for (i = 0; i < a.e; i++) {
      var j = e0 + i;
      g.u[j] = to[a.u[i]]; g.v[j] = to[a.v[i]]; g.row[j] = r0 + a.row[i]; g.name[j] = m0 + a.name[i]; g.rec[j] = a.rec[i] ? c0 + a.rec[i] : 0;
      g.flag[j] = a.flag[i]; g.len[j] = a.len[i]; g.at[j] = p0 + a.at[i];
    }
    g.pts.set(a.pts, p0 * 2);
    a.tags.forEach(function (t) { g.rows.push(a.land ? [t[0], t[1], a.land] : t); });
    a.recs.forEach(function (r) { r.old = !a.bikes; g.recs.push(r); });
    a.names.forEach(function (n) { g.names.push(n); });
    a.stops.forEach(function (s) { g.stops.set(to[s[0]], s); });
    if (a.spans) a.spans.forEach(function (x, e) { g.spans.set(e0 + e, x); });
    n0 += a.n; e0 += a.e; p0 += a.pts.length / 2;
  });
  g.at[E] = p0; g.n = N; g.e = E;
  meet(g);
  blockDuplicateRoads(g);
  return g;
}
// Two ways can have the same geometry even when their OSM nodes differ.
// Keep the restriction on the unmarked copy of a private track or service road.
function blockDuplicateRoads(g) {
  var restricted = new Map(), denied = /^(private|no)$/;
  function hasException(tags) {
    return Object.keys(tags).some(function (k) {
      return /^(foot|vehicle|motor_vehicle|motorcycle|atv|ohv|bicycle|motorcar|utv)$|:conditional$/.test(k);
    });
  }
  function matches(i, j) {
    var n = g.at[i + 1] - g.at[i];
    if (n !== g.at[j + 1] - g.at[j]) return false;
    var reverse = g.u[i] !== g.u[j];
    for (var k = 0; k < n; k++) {
      var a = 2 * (g.at[i] + k), b = 2 * (g.at[j] + (reverse ? n - k - 1 : k));
      if (g.pts[a] !== g.pts[b] || g.pts[a + 1] !== g.pts[b + 1]) return false;
    }
    return true;
  }
  for (var i = 0; i < g.e; i++) {
    var row = g.rows[g.row[i]], tags = row[1];
    if (!/^(track|service)$/.test(row[0]) || !denied.test(tags.access) || hasException(tags)) continue;
    var u = g.u[i], v = g.v[i];
    for (var p = g.head[u]; p < g.head[u + 1]; p++) {
      var j = g.touch[p];
      if (i === j || g.rec[j] || (g.u[j] !== v && g.v[j] !== v)) continue;
      var other = g.rows[g.row[j]], t = other[1];
      if (other[0] !== row[0] || t.access || hasException(t) || !matches(i, j)) continue;
      var key = g.row[j] + ':' + tags.access;
      if (!restricted.has(key)) {
        restricted.set(key, g.rows.length);
        g.rows.push([other[0], Object.assign({}, t, { access: tags.access })].concat(other.slice(2)));
      }
      g.row[j] = restricted.get(key);
    }
  }
}
function meet(g) {                      // the roads at each junction, one after the other
  var i, N = g.n, E = g.e;
  g.head = new Int32Array(N + 1);
  for (i = 0; i < E; i++) { g.head[g.u[i] + 1]++; g.head[g.v[i] + 1]++; }
  for (i = 0; i < N; i++) g.head[i + 1] += g.head[i];
  var fill = g.head.slice(); g.touch = new Int32Array(2 * E);
  for (i = 0; i < E; i++) { g.touch[fill[g.u[i]]++] = i; g.touch[fill[g.v[i]]++] = i; }
}
function groups(g, use, block) {        // which roads hang together, for this vehicle
  var up = new Int32Array(g.n), i, out = new Int32Array(g.e);
  for (i = 0; i < g.n; i++) up[i] = i;
  function top(x) { while (up[x] !== x) { up[x] = up[up[x]]; x = up[x]; } return x; }
  for (i = 0; i < g.e; i++) if (use(i) && !block[g.u[i]] && !block[g.v[i]]) up[top(g.u[i])] = top(g.v[i]);
  for (i = 0; i < g.e; i++) out[i] = !use(i) ? -1 : !block[g.u[i]] ? top(g.u[i]) : !block[g.v[i]] ? top(g.v[i]) : g.n + i;
  return out;
}
// Ways that are a climb by their own name ("Mount Whitney Mountaineer's Route"), and paths that OpenStreetMap grades as climbing (sac 5 and 6). A walker is
// sent there only where nothing else gets there, and is told; a machine or bicycle never goes on a graded one. "Climbers Trail" is mostly a steep footpath,
// "approach" and "access" lead to a climb, and a trail that bicycles or motorcycles may use is none, whatever it is called ("Scramble").
var CLIMB = /\b(mountaineer'?s'?|climber'?s?'?) route\b|\bcouloir\b(?! trail)|\bscramble\b(?! t\.?s\b)|\bvia ferrata\b/i;
function climbing(way, name) {
  if (way[2] === 'CH' || !PATH.test(way[0])) return 0;
  if (way[1].sac >= 5) return 2;
  return CLIMB.test(String(name || '').replace(/\u2019/g, "'")) && !/\b(approach|access)\b/i.test(name) && !/^(yes|designated)/.test(way[1].bicycle || '') && !/^(yes|designated)/.test(way[1].motorcycle || '') ? 1 : 0;
}
function unmarked(row) {
  var t = Object.assign({}, row[1]);
  Object.keys(t).forEach(function (k) { if (/^(access|vehicle|motor_vehicle|motorcar|motorcycle|atv|ohv|bicycle|foot)(:conditional)?$/.test(k) && /^(no|private)\b/.test(t[k])) delete t[k]; });
  return [row[0], t].concat(row.slice(2));
}
// A winter gate on a main road is often mapped as "no" for the whole year (both gates of SR 20 in the North Cascades).
// Where one of our closures covers that road for this vehicle, its days decide, not the gate. Without one the gate stays shut.
function winterGate(s) { return /^(gate|lift_gate|swing_gate)$/.test(s[1]) && s[2].access === 'no' && s[2].locked !== 'yes' && Object.keys(s[2]).every(function (k) { return k === 'access' || k === 'locked'; }); }
function ruled(g, kind) {
  var out = new Set();
  // The road that the closure names goes on beyond the gate, and no other road meets it there: then the gate is on that road and on nothing else
  function through(n, s) {
    if (!g.stops.has(n)) return false;
    var at = Array.from(g.touch.subarray(g.head[n], g.head[n + 1])).filter(function (x) { return !PATH.test(g.rows[g.row[x]][0]); });
    return at.length === 2 && at.every(function (x) { return calls(g.names[g.name[x]]).some(function (c) { return s.on.indexOf(c) >= 0; }); });
  }
  (g.known && g.closed || []).forEach(function (c) {
    if (!c.s.unsure && c.s.on && whom(c.s, kind)) c.edges.forEach(function (e) { if (BIG.test(g.rows[g.row[e]][0])) [g.u[e], g.v[e]].forEach(function (n) { if (through(n, c.s)) out.add(n); }); });
  });
  return out;
}
function givesWay(g, kind) { return Array.from(ruled(g, kind)).filter(function (n) { return winterGate(g.stops.get(n)); }).map(function (n) { return [g.nx[n] / ROUND, g.ny[n] / ROUND]; }); }      // for tools/check_shut.js
// The roads of the closures, and the same road beyond their edge as far as its own record marks it "no"
// too (the stage road past the Carrizo Impact Area). Only to find the reason: no route ever uses it.
function onward(g, out) {
  var ours = new Set(out.keys()), names = new Set(), ends = new Set(), more = [], grew = true;
  out.forEach(function (_, e) { if (g.name[e] && g.names[g.name[e]]) names.add(g.name[e]); ends.add(g.u[e]).add(g.v[e]); });
  for (var i = 0; i < g.e; i++) if (!ours.has(i) && names.has(g.name[i]) && Object.keys(unmarked(g.rows[g.row[i]])[1]).length < Object.keys(g.rows[g.row[i]][1]).length) more.push(i);
  while (grew) {
    grew = false;
    more = more.filter(function (e) {
      if (!ends.has(g.u[e]) && !ends.has(g.v[e])) return true;
      ours.add(e); ends.add(g.u[e]).add(g.v[e]); grew = true;
      return false;
    });
  }
  return ours;
}
var byName = {};
function shutBy(name) { return !!name && (byName[name] === undefined ? (byName[name] = LISTS.shutName(name)) : byName[name]); }
// A trip that may meet two dates (time zones, midnight) must pass every road and gate on both.
function onDays(row, rec, flag, kind, days, same) {
  var result;
  for (var i = 0; i < days.length; i++) {
    var next = judge(row, rec, flag, kind, days[i], same, days);
    if (!next) return null;
    if (result) next = Object.assign(next, { say: result.say | next.say, cost: Math.max(result.cost, next.cost) });      // the dearer of the two days: a limit that holds on one of them counts
    result = next;
  }
  return result;
}
// A trail that goes a few steps along a road closed to walkers only crosses it (Wahkeena Trail at the Columbia River Highway): those pieces of the road.
// Open ways at both ends, one of them a trail, all open on every day asked for; pieces that touch count together, 30 m at most, so they never add up to a
// walk along the road. Private stays private.
function crossings(g, said) {
  var meets = new Uint8Array(g.n), some = [], up = new Map(), long = new Map(), top = function (n) { while (up.has(n)) n = up.get(n); return n; };
  for (var p = 0; p < g.e; p++) {
    var row = g.rows[g.row[p]], own = row[1];
    if (/^motorway/.test(row[0])) continue;
    if (said(p)) { var bit = PATH.test(row[0]) ? 3 : 1; meets[g.u[p]] |= bit; meets[g.v[p]] |= bit; }
    else if (own.foot === 'no' && g.len[p] <= 30 && !own['foot:conditional'] && !own['access:conditional'] && !/^(no|private)$/.test(own.access || '') && !PATH.test(row[0])) some.push(p);
  }
  some = some.filter(function (p) { var a = meets[g.u[p]], b = meets[g.v[p]]; return a & b & 1 && (a | b) & 2; });
  some.forEach(function (p) { var a = top(g.u[p]), b = top(g.v[p]); if (a !== b) up.set(a, b); });
  some.forEach(function (p) { var t = top(g.u[p]); long.set(t, (long.get(t) || 0) + g.len[p]); });
  return new Set(some.filter(function (p) { return long.get(top(g.u[p])) <= 30; }));
}
// d: one day (1227) or several. ours: the roads of the closures (onward). shut: the closures that count, [{ how, edges, key }]. wish: roads (true: all) to take as on another day of the year, where their own record has a season (what the way would be without a closure)
function dress(g, kind, d, shut, wish, ours) {           // the network as this vehicle meets it on this day
  var w = { kind: kind, d: d, out: new Map(), last: new Map(), there: new Float32Array(g.e), back: new Float32Array(g.e), kmh: new Float32Array(g.e), say: new Uint32Array(g.e), block: new Uint8Array(g.n), least: 1e9 }, seen = new Map();
  var byRule = ruled(g, kind), days = [].concat(d);
  g.stops.forEach(function (s, n) { if (days.some(function (day) { return stopped(s, kind, day); }) && !(byRule.has(n) && winterGate(s))) w.block[n] = 1; });
  function same(i) { var rec = g.recs[g.rec[i]]; return rec && BIG.test(g.rows[g.row[i]][0]) ? sameRoad(g.names[g.name[i]], rec) : undefined; }
  function said(i) {
    var by = same(i), k = ((g.row[i] * 65536 + g.rec[i]) * 32 + (g.flag[i] & 31)) * 2 + (by === false ? 1 : 0), j = seen.get(k);
    if (j === undefined) seen.set(k, j = onDays(g.rows[g.row[i]], g.recs[g.rec[i]], g.flag[i], kind, days, by));
    return j;
  }
  var over = kind === 'foot' ? crossings(g, said) : null;
  for (var i = 0; i < g.e; i++) {
    var rec = g.recs[g.rec[i]], gone = kind !== 'foot' && shutBy(g.names[g.name[i]]), j = gone ? null : said(i);      // gone: "Closed Road", by its own name, as in the popup and "What are you driving?"
    if (over && over.has(i)) {
      var walk = g.rows[g.row[i]].slice();
      walk[1] = Object.assign({}, walk[1], { foot: 'yes' });
      j = onDays(walk, rec, g.flag[i], kind, days, same(i));
    }
    if (!j && !gone && wish && (wish === true || wish.has(i))) j = judge(g.rows[g.row[i]], rec, g.flag[i], kind, 715, same(i)) || judge(g.rows[g.row[i]], rec, g.flag[i], kind, 1015, same(i)) || judge(g.rows[g.row[i]], rec, g.flag[i], kind, 415, same(i));
    // A road of a closure that its own record marks "no" as well: the closure is still the reason to give
    if (!j && wish && ours.has(i)) j = judge(unmarked(g.rows[g.row[i]]), null, g.flag[i], kind, 715, same(i));
    // An OSM OHV tag on a numbered BLM track is not an agency listing.
    // A missing record can be a gap between two restricted stretches.
    if (j && MOTOR[kind] && kind !== 'car' && !rec && (g.flag[i] & 3) === 1 &&
        g.rows[g.row[i]][0] === 'track' && /^BLM\s+[A-Z-]*\d/i.test(g.names[g.name[i]]) &&
        !(j.say & F.norec)) {
      j = Object.assign({}, j, { cost: j.cost * 1.25, say: j.say | F.norec });
    }
    var climb = j ? climbing(g.rows[g.row[i]], g.names[g.name[i]]) : 0;
    if (climb && kind === 'foot') j = Object.assign({}, j, { cost: j.cost * 1000, say: j.say | F.climb });
    else if (climb === 2) j = null;
    w.there[i] = j && j.only >= 0 ? j.cost : Infinity;
    w.back[i] = j && j.only <= 0 ? j.cost : Infinity;
    if (j) { w.kmh[i] = j.kmh; w.say[i] = j.say; if (j.cost < w.least) w.least = j.cost; }
  }
  var doubt = new Set();
  (shut || []).forEach(function (c) {
    c.edges.forEach(function (e) {
      var to = c.how === 'shut' ? w.out : w.last;
      if (to.has(e)) to.get(e).push(c.key); else to.set(e, [c.key]);
      if (c.how !== 'shut' && c.how !== 'usual') doubt.add(e);
    });
  });
  w.doubt = doubt;
  doubt.forEach(function (e) { w.there[e] *= 6; w.back[e] *= 6; });         // as for the other doubts: only where nothing else gets there. A pass usually open by now costs no more: the way says "check first"
  w.out.forEach(function (_, e) { w.there[e] = w.back[e] = Infinity; });
  w.group = groups(g, function (i) { return w.there[i] < Infinity || w.back[i] < Infinity; }, w.block);
  // A junction splits a road into edges. Count usable edges once per
  // connected group, stopping as soon as it exceeds the stub threshold.
  w.lengths = new Map();
  for (var e = 0; e < g.e; e++) {
    var group = w.group[e];
    if (group < 0) continue;
    var length = w.lengths.get(group) || 0;
    if (length <= 150) w.lengths.set(group, length + g.len[e]);
  }
  w.any = groups(g, function () { return true; }, new Uint8Array(g.n));
  return w;
}

// ---- From a point to the nearest road, in each group of roads that hang together
function snaps(g, group, p) {
  var px = p[0] * ROUND, py = p[1] * ROUND, mx = Math.cos(p[1] * RAD) * 111320 / ROUND, my = MY / ROUND, best = new Map(), rx = REACH / mx, ry = REACH / my;
  for (var e = 0; e < g.e; e++) {
    if (group[e] < 0) continue;
    var had = best.get(group[e]), lim = had ? had.far : REACH;
    for (var i = g.at[e]; i < g.at[e + 1] - 1; i++) {
      var ax = g.pts[2 * i] - px, ay = g.pts[2 * i + 1] - py, bx = g.pts[2 * i + 2] - px, by = g.pts[2 * i + 3] - py;
      if (ax > rx && bx > rx || ax < -rx && bx < -rx || ay > ry && by > ry || ay < -ry && by < -ry) continue;
      ax *= mx; bx *= mx; ay *= my; by *= my;
      var vx = bx - ax, vy = by - ay, t = Math.max(0, Math.min(1, -(ax * vx + ay * vy) / (vx * vx + vy * vy || 1))), off = Math.hypot(ax + t * vx, ay + t * vy);
      if (off < lim) { lim = off; had = { e: e, i: i, t: t, far: off, group: group[e] }; best.set(group[e], had); }
    }
  }
  best.forEach(function (s) {
    s.at = [(g.pts[2 * s.i] + (g.pts[2 * s.i + 2] - g.pts[2 * s.i]) * s.t) / ROUND, (g.pts[2 * s.i + 1] + (g.pts[2 * s.i + 3] - g.pts[2 * s.i + 1]) * s.t) / ROUND];
    var before = 0, all = 0;
    for (var i = g.at[s.e]; i < g.at[s.e + 1] - 1; i++) {
      var l = Math.hypot((g.pts[2 * i + 2] - g.pts[2 * i]) * mx, (g.pts[2 * i + 3] - g.pts[2 * i + 1]) * my);
      all += l;
      before += i < s.i ? l : i === s.i ? l * s.t : 0;
    }
    s.part = all ? before / all : 0;           // how far along the road the point is, 0 to 1
  });
  return best;
}
// One place on the network for each point. Points that can be joined should be: the group of roads that reaches the most of
// them wins, and among those the nearest. A lone scrap of road beside the point must not spoil the trip.
function place(all, lengths) {
  var tally = new Map();
  all.forEach(function (m) { m.forEach(function (s, id) { var t = tally.get(id) || { n: 0, far: 0 }; t.n++; t.far += s.far; tally.set(id, t); }); });
  var order = Array.from(tally.entries()).sort(function (a, b) { return b[1].n - a[1].n || a[1].far - b[1].far; });
  return all.map(function (m) {
    var near = null;
    m.forEach(function (s) { if (!near || s.far < near.far) near = s; });
    for (var i = 0; i < order.length && order[i][1].n > 1; i++) {
      var connected = m.get(order[i][0]);
      if (!connected) continue;
      // A point already on a usable road must not jump to a different road
      // across open ground merely because that road connects to another pin.
      // Up to 150 m both pins may still share the next road, and a short stub
      // (a driveway) is weak evidence of the road that was meant.
      if (near.far <= 15 && connected.far > 150 && lengths.get(near.group) > 150) return near;
      return connected;
    }
    return near;
  });
}

// ---- A*: the cheapest way from one place on the network to another
function Heap() { this.k = []; this.v = []; }
Heap.prototype.push = function (key, val) {
  var k = this.k, v = this.v, i = k.length;
  while (i > 0) { var p = (i - 1) >> 1; if (k[p] <= key) break; k[i] = k[p]; v[i] = v[p]; i = p; }
  k[i] = key; v[i] = val;
};
Heap.prototype.pop = function () {
  var k = this.k, v = this.v, out = v[0], key = k.pop(), val = v.pop(), n = k.length, i = 0;
  if (n) {
    for (;;) { var c = 2 * i + 1; if (c >= n) break; if (c + 1 < n && k[c + 1] < k[c]) c++; if (k[c] >= key) break; k[i] = k[c]; v[i] = v[c]; i = c; }
    k[i] = key; v[i] = val;
  }
  return out;
};
function search(g, w, a, b) {
  var cost = new Float64Array(g.n).fill(Infinity), came = new Int32Array(g.n).fill(-1), done = new Uint8Array(g.n), heap = new Heap();
  var gx = b.at[0] * ROUND, gy = b.at[1] * ROUND, mx = Math.cos(b.at[1] * RAD) * 111320 / ROUND * 0.985, my = MY / ROUND * 0.985, least = w.least * 0.98;
  function left(n) { return Math.hypot((g.nx[n] - gx) * mx, (g.ny[n] - gy) * my) * least; }
  var best = Infinity, end = -1, L = g.len, direct = false;
  if (a.e === b.e) {
    var run = b.part - a.part, c = (run >= 0 ? w.there : w.back)[a.e];
    if (c < Infinity) { best = Math.abs(run) * L[a.e] * c; direct = true; }
  }
  function first(n, c) { if (c < cost[n]) { cost[n] = c; heap.push(c + left(n), n); } }
  if (w.back[a.e] < Infinity) first(g.u[a.e], a.part * L[a.e] * w.back[a.e]);
  if (w.there[a.e] < Infinity) first(g.v[a.e], (1 - a.part) * L[a.e] * w.there[a.e]);
  while (heap.k.length) {
    if (heap.k[0] >= best) break;
    var n = heap.pop();
    if (done[n]) continue;
    done[n] = 1;
    if (w.block[n]) continue;
    if (n === g.u[b.e] && w.there[b.e] < Infinity) { var c1 = cost[n] + b.part * L[b.e] * w.there[b.e]; if (c1 < best) { best = c1; end = 0; direct = false; } }
    if (n === g.v[b.e] && w.back[b.e] < Infinity) { var c2 = cost[n] + (1 - b.part) * L[b.e] * w.back[b.e]; if (c2 < best) { best = c2; end = 1; direct = false; } }
    for (var i = g.head[n]; i < g.head[n + 1]; i++) {
      var e = g.touch[i], fwd = g.u[e] === n, to = fwd ? g.v[e] : g.u[e], c3 = cost[n] + L[e] * (fwd ? w.there[e] : w.back[e]);
      if (c3 < cost[to]) { cost[to] = c3; came[to] = e; heap.push(c3 + left(to), to); }
    }
  }
  if (best === Infinity) return null;
  if (direct) return [[a.e, a.part, b.part]];
  var way = [], at = end ? g.v[b.e] : g.u[b.e];
  way.push([b.e, end ? 1 : 0, b.part]);
  while (came[at] >= 0) { var q = came[at], f = g.u[q] !== at; way.push([q, f ? 0 : 1, f ? 1 : 0]); at = f ? g.u[q] : g.v[q]; }
  way.push([a.e, a.part, at === g.v[a.e] && (at !== g.u[a.e] || w.there[a.e] < Infinity && 1 - a.part < a.part) ? 1 : 0]);
  return way.reverse();
}
// The line of a road from one part of it (0 to 1) to another, either way round
function piece(g, e, from, to) {
  var pts = [], i, mx = Math.cos(g.pts[2 * g.at[e] + 1] / ROUND * RAD), dist = [0], back = from > to, a = Math.min(from, to), b = Math.max(from, to);
  for (i = g.at[e]; i < g.at[e + 1]; i++) {
    pts.push([g.pts[2 * i] / ROUND, g.pts[2 * i + 1] / ROUND]);
    if (pts.length > 1) { var p = pts[pts.length - 2], q = pts[pts.length - 1]; dist.push(dist[dist.length - 1] + Math.hypot((q[0] - p[0]) * mx, q[1] - p[1])); }
  }
  var all = dist[dist.length - 1] || 1, out = [];
  function on(f) {
    for (var j = 1; j < pts.length; j++) if (dist[j] >= f * all || j === pts.length - 1) {
      var t = Math.max(0, Math.min(1, (f * all - dist[j - 1]) / (dist[j] - dist[j - 1] || 1)));
      return [pts[j - 1][0] + (pts[j][0] - pts[j - 1][0]) * t, pts[j - 1][1] + (pts[j][1] - pts[j - 1][1]) * t];
    }
  }
  out.push(on(a));
  for (i = 0; i < pts.length; i++) if (dist[i] > a * all + 1e-9 && dist[i] < b * all - 1e-9) out.push(pts[i]);
  out.push(on(b));
  return back ? out.reverse() : out;
}
// The notes about land for a road that crosses other land than that of most of it: each kind with its own metres, of the part that is used
var LANDS = { tribal: F.tribal, military: F.military, ground: F.ground };
function lands(g, w, e, from, to, sums) {
  var lo = Math.min(from, to) * g.len[e], hi = Math.max(from, to) * g.len[e], most = g.flag[e] & 3, by = {}, rest = hi - lo, rec = g.recs[g.rec[e]], row = g.rows[g.row[e]];
  g.spans.get(e).forEach(function (x) { var m = Math.max(0, Math.min(hi, x[2]) - Math.max(lo, x[1])); if (m) { by[x[0]] = (by[x[0]] || 0) + m; rest -= m; } });
  Object.keys(by).forEach(function (kind) {
    var j = onDays(row, rec, g.flag[e] & ~3 | +kind, w.kind, [].concat(w.d), rec && BIG.test(row[0]) ? sameRoad(g.names[g.name[e]], rec) : undefined), say = j ? j.say : +kind === 2 ? F.tribal : +kind === 3 ? F.military : 0;
    // A BLM road can cross ground outside the public land record even when its
    // line has a gap there. Warn for the part of the trip that crosses it.
    if (+kind === 0 && rec && rec[0] === 'B' && rec[2] === 'open' && MOTOR[w.kind]) say |= F.ground;
    Object.keys(LANDS).forEach(function (k) { if (say & LANDS[k]) sums[k] += by[kind]; });
  });
  Object.keys(LANDS).forEach(function (k) { if (w.say[e] & LANDS[k]) sums[k] -= hi - lo - rest; });      // counted for the whole piece before
}
function tell(g, w, way, a, b) {           // a found way, as the page needs it
  var out = { ok: true, metres: 0, secs: 0, parts: [], sums: {}, gates: 0, fords: 0, seasons: [], lists: [], offs: [], limits: [], via: [], maybe: {}, runs: [], off: [a.far, b.far], ends: [a.at, b.at] }, names = new Map(), seen = {};
  Object.keys(F).forEach(function (k) { out.sums[k] = 0; });
  way.forEach(function (s, n) {
    var e = s[0], m = Math.abs(s[2] - s[1]) * g.len[e], say = w.say[e], line = piece(g, e, s[1], s[2]);
    if (m < 0.5 && way.length > 1) return;
    out.metres += m;
    out.secs += m / (w.kmh[e] / 3.6);
    Object.keys(F).forEach(function (k) { if (say & F[k]) out.sums[k] += m; });
    if (g.spans && g.spans.has(e)) lands(g, w, e, s[1], s[2], out.sums);
    if (say & F.offseason) { var x = g.recs[g.rec[e]], n1 = x[0] === 'N', o = (n1 ? x[1] : field(x, 'state_trail')) + ', closed ' + LISTS.dates(n1 ? x[2] : field(x, 'state_off')) + (n1 ? '' : ' by the state, though the route is on the Forest Service\u2019s motor vehicle use map'); if (out.offs.indexOf(o) < 0) out.offs.push(o); }
    if (say & F.unread) { var lim = g.recs[g.rec[e]]; lim = lim[0] === 'B' ? lim[3] : field(lim, 'second'); if (out.limits.indexOf(lim) < 0) out.limits.push(lim); }
    // A nearby record can warn about a width without proving the way is open.
    if (w.kind === 'atv' || w.kind === 'utv') {
      var entry = g.recs[g.rec[e]];
      if (entry && entry[0] === 'B' && !BIG.test(g.rows[g.row[e]][0])) {
        var width = /^BLM: Only vehicles (under (\d+) inches(?= wide\b)|(\d+) inches wide or less)\b/i.exec(entry[3]);
        if (width && (w.kind === 'utv' || +(width[2] || width[3]) <= 50)) {
          if (!out.widths) out.widths = [];
          if (out.widths.indexOf(width[1]) < 0) out.widths.push(width[1]);
        }
      }
    }
    if (say & F.official && out.lists.indexOf(g.recs[g.rec[e]][3]) < 0) out.lists.push(g.recs[g.rec[e]][3]);
    if (say & F.season) { var t = g.rows[g.row[e]][1], r = g.recs[g.rec[e]]; if (r && /^[RT]$/.test(r[0]) && LISTS.record(r, field).p.nodates && out.seasons.indexOf(NODATES) < 0) out.seasons.unshift(NODATES); Object.keys(t).forEach(function (k) { if ((/conditional$/.test(k) || k === 'seasonal') && out.seasons.indexOf(t[k]) < 0 && out.seasons.length < 3) out.seasons.push(t[k]); }); }
    var bare = !!(say & (F.norec | F.near | F.alpine | F.unlisted | F.wide | F.doubt | F.cross | F.offseason | F.unread | F.called)) || w.last.has(e), last = out.parts[out.parts.length - 1];
    if (last && last.bare === bare) last.line = last.line.concat(line.slice(1)); else out.parts.push({ bare: bare, line: line });
    if (w.last.has(e)) w.last.get(e).forEach(function (k) { out.maybe[k] = (out.maybe[k] || 0) + m; });
    if (g.flag[e] & 8) out.fords++;
    if (n < way.length - 1) {
      var node = s[2] > s[1] ? g.v[e] : g.u[e], stop = g.stops.get(node);
      if (stop && !seen[node]) { seen[node] = 1; if (stop[1] === 'ford') out.fords++; else out.gates++; }
    }
    var name = g.names[g.name[e]], run = out.runs[out.runs.length - 1];
    if (run && run.name === (name || '')) run.line = run.line.concat(line.slice(1)); else out.runs.push({ name: name || '', line: line });      // the way by the names of its roads, for js/permits.js
    if (name) names.set(name, (names.get(name) || 0) + m);
    // The Rubicon Trail near Lake Tahoe (there is another one in Utah): js/plan.js adds the county's event closures
    if (/^Rubicon Trail( \(FR|$)/.test(name) && line[0][0] > -120.34 && line[0][0] < -120.16 && line[0][1] > 38.99 && line[0][1] < 39.06) out.rubicon = true;
  });
  var most = Array.from(names.entries()).sort(function (x, y) { return y[1] - x[1]; }).slice(0, 3).filter(function (x) { return x[1] > out.metres * 0.08; }).map(function (x) { return x[0]; });
  names.forEach(function (m, n) { if (most.indexOf(n) >= 0) out.via.push(n); });           // in the order they are reached
  return out;
}
// d and date: the day of the trip, or the days where two may count ([1231, 101], ["2026-12-31", "2027-01-01"]). date and list (the places of layers/permits.json): without them no closure is known here
function solve(g, kind, d, pts, straight, date, list) {
  if (date && list) g = cut(g, list);
  var on = date && list ? closed(g, list).map(function (c) { return { key: c.key, edges: c.edges, how: whom(c.s, kind) ? stands(c.s, date) : '' }; }).filter(function (c) { return c.how; }) : [];
  g.known = !!(date && list);
  var id = kind + d + g.known + on.map(function (c) { return c.key + c.how; }).join();
  if (!g.worn || g.wornBy !== id) { g.worn = dress(g, kind, d, on); g.wornBy = id; g.free = g.freest = null; }
  var w = g.worn, at = place(pts.map(function (p) { return snaps(g, w.group, p); }), w.lengths), legs = [], inside = [], free = null;
  // A pin on a road that explicitly excludes this vehicle must not jump across
  // open ground to a distant road. Keep the existing tolerance for nearby junctions.
  if (kind === 'atv' || kind === 'utv') {
    at.forEach(function (s, i) {
      if (!s || s.far <= 150) return;
      var near = null;
      snaps(g, w.any, pts[i]).forEach(function (n) { if (!near || n.far < near.far) near = n; });
      if (near && near.far <= 15 && shutTo(g.rows[g.row[near.e]][1], kind, d)) at[i] = null;
    });
  }
  if (w.out.size) {                     // the same without those closures: which one a trip begins or ends in, and which one it goes around
    if (!g.free) g.free = dress(g, kind, d, on.filter(function (c) { return c.how !== 'shut'; }), w.out, onward(g, w.out));
    free = place(pts.map(function (p) { return snaps(g, g.free.group, p); }), g.free.lengths);
    inside = pts.map(function (p, i) {
      var near = null;
      snaps(g, g.free.group, p).forEach(function (s) { if (!near || s.far < near.far) near = s; });
      return near && w.out.has(near.e) && near.far < 400 && (!at[i] || at[i].far > near.far + 5) ? w.out.get(near.e) : null;
    });
  }
  function met(net, a, b) {             // the closures on the way there would be
    var keys = [];
    (a && b && a.group === b.group && search(g, net, a, b) || []).forEach(function (s) { if (Math.abs(s[2] - s[1]) * g.len[s[0]] > 0.5) (w.out.get(s[0]) || []).forEach(function (k) { if (keys.indexOf(k) < 0) keys.push(k); }); });
    return keys;
  }
  // The closures that may hold that day and that this way goes around: those on the way it would take if they were not there. Said by name, never a silent detour
  // Also one that it runs over for a piece and goes around for the rest: then the key is in leg.maybe too
  function skirted(leg, i, way) {
    if (!leg.ok || leg.straight || !leg.maybe || !w.doubt.size) return;
    if (!w.easy) {
      w.easy = Object.assign({}, w, { there: w.there.slice(), back: w.back.slice() });
      w.doubt.forEach(function (e) { w.easy.there[e] /= 6; w.easy.back[e] /= 6; });
    }
    var how = {}, left = {}, keys, mine = new Set((way || []).filter(function (s) { return s[1] !== s[2]; }).map(function (s) { return s[0]; }));
    on.forEach(function (c) { how[c.key] = c.how; });
    (search(g, w.easy, at[i - 1], at[i]) || []).forEach(function (s) {
      var m = mine.has(s[0]) ? 0 : Math.abs(s[2] - s[1]) * g.len[s[0]];
      if (m > 0) (w.last.get(s[0]) || []).forEach(function (k) { if (how[k] !== 'usual') left[k] = (left[k] || 0) + m; });
    });
    keys = Object.keys(left).filter(function (k) { return left[k] > Math.max(0.5, (leg.maybe[k] || 0) / 2); });      // a few metres beside a long way over it are no way around
    if (keys.length) leg.skirts = keys;
  }
  function closure(leg, i, way) {
    skirted(leg, i, way);
    var a = inside[i - 1], b = inside[i];
    if (a || b) leg.inside = [a || [], b || []];
    if (!free || leg.straight) return leg;
    var keys = met(g.free, free[i - 1], free[i]);
    if (!leg.ok && !keys.length) {      // the road goes on past the closure, and its own record has a season there: look once more with every season open
      if (!g.freest) g.freest = dress(g, kind, d, on.filter(function (c) { return c.how !== 'shut'; }), true, onward(g, w.out));
      var ends = place([pts[i - 1], pts[i]].map(function (p) { return snaps(g, g.freest.group, p); }), g.freest.lengths);
      keys = met(g.freest, ends[0], ends[1]);
    }
    if (keys.length) leg.around = keys;
    if (!leg.ok && keys.length) leg.why = 'closure';
    return leg;
  }
  for (var i = 1; i < pts.length; i++) {
    if (straight[i]) {
      var leg = closure({ straight: true }, i), runs = date && list ? rejudge(g, kind, [pts[i - 1], pts[i]], date, list) : {};
      var over = date && list ? crossed(g, kind, [pts[i - 1], pts[i]], date, list) : {};
      Object.keys(runs).forEach(function (k) {
        if (runs[k] === 'beside' && over[k] === 'shut') delete runs[k];
        else delete over[k];
      });
      if (Object.keys(runs).length) leg.over = runs;
      if (Object.keys(over).length) leg.cross = over;
      legs.push(leg);
      continue;
    }
    var a = at[i - 1], b = at[i], way = a && b && a.group === b.group ? search(g, w, a, b) : null;
    if (way) {
      var found = tell(g, w, way, a, b);
      // A closed road can move both pins to the same point on a different road.
      // A zero-length leg cannot connect two distinct pins off that road.
      if (!found.metres && (a.far > 15 || b.far > 15) &&
          (pts[i - 1][0] !== pts[i][0] || pts[i - 1][1] !== pts[i][1])) {
        legs.push(closure({ ok: false, why: 'apart', end: -1 }, i));
      } else legs.push(closure(found, i, way));
      continue;
    }
    // Why not: too far from any road, a road there that its record shuts to this vehicle, or no road at all
    var all = [pts[i - 1], pts[i]].map(function (p) { return snaps(g, w.any, p); }), meets = false;
    all[0].forEach(function (s, id) { if (all[1].has(id)) meets = true; });
    legs.push(closure({ ok: false, why: !a || !b ? (all[a ? 1 : 0].size ? 'shut' : 'far') : meets ? 'shut' : 'apart', end: !a ? 0 : !b ? 1 : -1 }, i));
  }
  return legs;
}
// The closures that a line runs along on a day (over a closed stretch, or for more than 30 m): { key: how }. For a trip that is followed, and for a straight leg
function rejudge(g, kind, line, date, list) {
  var out = {};
  g = cut(g, list);
  var lies = under(g, line, kind);
  closed(g, list).forEach(function (c) {
    var how = whom(c.s, kind) ? stands(c.s, date) : '';
    if (!how) return;
    if (c.edges.some(lies.worth)) { out[c.key] = how; return; }      // also a stretch shorter than 30 m
    var sum = c.edges.reduce(function (m, e) { return m + (lies.get(e) || 0); }, 0);
    if (sum > 30) { out[c.key] = how; return; }
    if (lies.beside(c.edges) > 30) out[c.key] = how === 'shut' ? 'beside' : how;      // a straight or shifted line close to it: which road it means is not known, also when another one is nearer
  });
  return out;
}
// The closures whose roads a straight line crosses that day: { key: 'shut' }. A line drawn by hand can go through a closed place without running along any of its roads
function crossed(g, kind, line, date, list) {
  var out = {};
  g = cut(g, list);
  function side(ax, ay, bx, by, x, y) { return (bx - ax) * (y - ay) - (by - ay) * (x - ax); }
  closed(g, list).forEach(function (c) {
    if (!whom(c.s, kind) || stands(c.s, date) !== 'shut') return;
    if (c.edges.some(function (e) {
      for (var i = g.at[e]; i < g.at[e + 1] - 1; i++) for (var j = 1; j < line.length; j++) {
        var a = [g.pts[2 * i], g.pts[2 * i + 1]], b = [g.pts[2 * i + 2], g.pts[2 * i + 3]], p = [line[j - 1][0] * ROUND, line[j - 1][1] * ROUND], q = [line[j][0] * ROUND, line[j][1] * ROUND];
        if (side(a[0], a[1], b[0], b[1], p[0], p[1]) * side(a[0], a[1], b[0], b[1], q[0], q[1]) < 0 && side(p[0], p[1], q[0], q[1], a[0], a[1]) * side(p[0], p[1], q[0], q[1], b[0], b[1]) <= 0) return true;      // <=: through a bend or a junction of it
      }
      return false;
    })) out[c.key] = 'shut';
  });
  return out;
}
// A crossing of a closed way takes priority over a nearby segment of it.
function followed(g, kind, line, across, date, list) {
  var on = rejudge(g, kind, line, date, list);
  (across || []).forEach(function (part) {
    var crossings = crossed(g, kind, part, date, list);
    Object.keys(crossings).forEach(function (key) { on[key] = crossings[key]; });
  });
  return on;
}
// Which roads a line lies on, and for how many metres: Map(edge: metres). worth(): is that enough to say that the line uses the road?
function under(g, line, kind) {
  var k = Math.cos(line[0][1] * RAD) * 111320 / ROUND, my = MY / ROUND, cell = 60, grid = new Map(), on = new Map(), exact = new Map(), close = [], L = line.map(function (p) { return [p[0] * ROUND * k, p[1] * ROUND * my]; }), i, j, e;
  function id(x, y) { return Math.floor(x / cell) + ' ' + Math.floor(y / cell); }
  function each(f) {
    for (i = 1; i < L.length; i++) {
      var dx = L[i][0] - L[i - 1][0], dy = L[i][1] - L[i - 1][1], m = Math.hypot(dx, dy), n = Math.ceil(m / 2);
      for (j = 0; j < n; j++) f(L[i - 1][0] + dx * (j + 0.5) / n, L[i - 1][1] + dy * (j + 0.5) / n, dx / m, dy / m, m / n, i);
    }
  }
  function key(x, y) { return Math.round(x) + ' ' + Math.round(y); }
  var W = Infinity, S = Infinity, E = -Infinity, N = -Infinity, r4 = around(g), ends = line.map(function (p) { return key(p[0] * ROUND, p[1] * ROUND); }), mine = new Set(ends), points = new Set();
  each(function (x, y) { for (var a = -1; a < 2; a++) for (var b = -1; b < 2; b++) { var c = id(x + a * cell, y + b * cell); if (!grid.has(c)) grid.set(c, []); } });
  line.forEach(function (p) { W = Math.min(W, p[0] * ROUND); E = Math.max(E, p[0] * ROUND); S = Math.min(S, p[1] * ROUND); N = Math.max(N, p[1] * ROUND); });
  for (e = 0; e < g.e; e++) {
    if (r4[4 * e] > E + 20 || r4[4 * e + 2] < W - 20 || r4[4 * e + 1] > N + 20 || r4[4 * e + 3] < S - 20) continue;
    for (i = g.at[e]; i < g.at[e + 1]; i++) { var at = key(g.pts[2 * i], g.pts[2 * i + 1]); if (mine.has(at)) points.add(at); }
    for (i = g.at[e]; i < g.at[e + 1] - 1; i++) {
      var a = [g.pts[2 * i] * k, g.pts[2 * i + 1] * my, g.pts[2 * i + 2] * k, g.pts[2 * i + 3] * my, e], n = Math.ceil(Math.hypot(a[2] - a[0], a[3] - a[1]) / 30) || 1, had = '';
      for (j = 0; j <= n; j++) { var c = id(a[0] + (a[2] - a[0]) * j / n, a[1] + (a[3] - a[1]) * j / n); if (c !== had && grid.has(c)) grid.get(c).push(a); had = c; }
    }
  }
  each(function (x, y, dx, dy, m, nr) {         // the road this bit of the line lies on: the nearest one that goes the same way, not the trail beside it
    var best = null, least = 8, nearest = Infinity, sits = false, all = new Set();
    for (var p = -1; p < 2; p++) for (var q = -1; q < 2; q++) (grid.get(id(x + p * cell, y + q * cell)) || []).forEach(function (a) {
      var vx = a[2] - a[0], vy = a[3] - a[1], v = Math.hypot(vx, vy), t = v ? Math.max(0, Math.min(1, ((x - a[0]) * vx + (y - a[1]) * vy) / v / v)) : 0, d = Math.hypot(a[0] + t * vx - x, a[1] + t * vy - y);
      if (v && d < 8 && Math.abs(vx * dx + vy * dy) >= 0.85 * v) { all.add(a[4]); nearest = Math.min(nearest, d); }
      var way = g.rows[g.row[a[4]]][1].oneway, own = d;
      if (way && kind !== 'foot' && (vx * dx + vy * dy) * (way === '-1' ? -1 : 1) < 0) d += 4;      // the other half of a divided road
      if (v && d < least && Math.abs(vx * dx + vy * dy) >= 0.85 * v) { least = d; best = a[4]; sits = own < 2; }
    });
    if (best !== null) on.set(best, (on.get(best) || 0) + m);
    if (best !== null && sits) exact.set(best, (exact.get(best) || 0) + m);
    // Not on any road's own line: drawn by hand, or shifted. A route runs from one of the road's own points to the next; only where it begins or ends on the way between two is it off by the rounding
    if (all.size && nearest > (points.has(ends[nr - 1]) || points.has(ends[nr]) ? 0.8 : 0.1)) close.push([all, m]);
  });
  var long = 0;
  L.forEach(function (p, i) { if (i) long += Math.hypot(p[0] - L[i - 1][0], p[1] - L[i - 1][1]); });
  // Is this road part of the way? 10 m on its very line will do, however long the road is: a short piece of a long one can be closed since. Only crossed, it is not
  on.worth = function (e) { return on.has(e) && (on.get(e) >= Math.min(30, g.len[e] / 2, long / 2) || (exact.get(e) || 0) >= 10); };
  on.beside = function (edges) { var mine = new Set(edges); return close.reduce(function (sum, c) { return sum + (Array.from(c[0]).some(function (e) { return mine.has(e); }) ? c[1] : 0); }, 0); };
  on.near = function (n) { var x = g.nx[n] * k, y = g.ny[n] * my; return grid.has(id(x, y)) && L.some(function (p, i) { return i && i < L.length - 1 && Math.hypot(p[0] - x, p[1] - y) < 3; }) && Array.from(g.touch.subarray(g.head[n], g.head[n + 1])).some(function (e) { return on.has(e); }); };      // does it pass this junction or gate, on a road of its own? Not one on the road beside it or below it
  return on;
}
// A trip that is followed on another day than it was planned for: the roads, trails and gates on its line that were to be had on the days it was planned for (was;
// none known: in any season) and by their own records are not today (now). [[name, the record's words], ...]; state: names of state trails closed today that a road shares
function seasons(g, kind, line, was, now) {
  var on = under(g, line, kind), out = { shut: [], state: [] };
  function word(t) { return Object.keys(t).filter(function (x) { return /:conditional$/.test(x); }).map(function (x) { return t[x]; })[0] || ''; }
  function put(list, x) { if (!list.some(function (y) { return y.join() === x.join(); })) list.push(x); }
  on.forEach(function (m, e) {
    if (!on.worth(e)) return;
    var row = g.rows[g.row[e]], rec = g.recs[g.rec[e]], same = rec && BIG.test(row[0]) ? sameRoad(g.names[g.name[e]], rec) : undefined, name = g.names[g.name[e]] || '';
    function by(days) { return onDays(row, rec, g.flag[e], kind, days, same); }
    var today = by(now), then = was ? by(was) : by([715]) || by([1015]) || by([415]);
    if (then && !today) put(out.shut, [name, word(row[1])]);
    else if (today && today.say & F.offseason && !(then && was && then.say & F.offseason)) put(out.state, [rec[1] || name]);
  });
  var rule = ruled(g, kind);
  g.stops.forEach(function (s, n) {
    if (rule.has(n) && winterGate(s) || !on.near(n)) return;
    if (now.some(function (d) { return stopped(s, kind, d); }) && !(was || [715, 1015, 415]).every(function (d) { return stopped(s, kind, d); })) put(out.shut, ['a gate', word(s[2])]);
  });
  return out;
}
// What the page needs to say about these closures
// on: where the trip may meet two dates and it is closed on one of them only, that one
function about(g, date) {
  var out = {};
  ((g.cutNet || g).closed || []).forEach(function (c) { out[c.key] = { name: c.s.name, who: c.s.who, how: stands(c.s, date), days: c.s.days || [], late: !!c.s.late, usual: c.s.usual || '', unsure: c.s.unsure || '', by: c.h.by, link: c.h.link, read: c.h.read };
    var how = out[c.key].how, on = [].concat(date).filter(function (d) { return stands(c.s, d) === how; });
    if (how && on.length < [].concat(date).length) out[c.key].on = on;
  });
  return out;
}

// ---- Which areas a trip needs, and the talk with the page
function areasFor(list, pts, pad) {
  return list.filter(function (a) {
    return pts.some(function (p, i) {
      var q = pts[i + 1] || p, wx = pad + 0.2 * Math.abs(p[0] - q[0]), wy = pad + 0.2 * Math.abs(p[1] - q[1]);
      return a.box[0] < Math.max(p[0], q[0]) + wx && a.box[2] > Math.min(p[0], q[0]) - wx && a.box[1] < Math.max(p[1], q[1]) + wy && a.box[3] > Math.min(p[1], q[1]) - wy;
    });
  });
}
// The closures (layers/permits.json; saved with an area for use without signal), read again after half an hour. Each request gets the list together with where it came from:
// { list, saved, stale }. list null: it did not come, and the page says so. saved: the copy on the device, used without signal: the day it was saved, or '' where no day is known;
// null: from the network. stale: not renewed. Such an answer is never changed afterwards: a trip and a trip that is followed may each hold their own.
// The worker of the site marks its copy (X-No-Signal, X-BCM-Saved, X-BCM-Saved-At); an older one hands it out without a word. So a list without the mark is held against the server's own version
// by a HEAD request, which every version of sw.js lets through to the network.
function closureList(env) {
  var kept = null, asked = 0, asking = null, HOUR = 36e5;
  function version(r) { return (r.headers.get('ETag') || '').replace(/^W\//, ''); }
  function soon() { asked = env.now() - 29 * 60000; }      // asked again in a minute
  function limited(ms, options) { var stop = new AbortController(), t = setTimeout(function () { stop.abort(); }, ms); return { ask: env.fetch(env.url(), Object.assign({ signal: stop.signal }, options)), done: function () { clearTimeout(t); } }; }
  function unmarked(r, head) {             // true: a saved copy that does not say so
    if (!env.online()) return Promise.resolve(true);
    return head.then(function (h) {
      if (!h || !h.ok) return true;
      var a = version(r), b = version(h), sent = Date.parse(r.headers.get('Date') || '');
      return a && b ? a !== b : !(env.now() - sent <= 3 * HOUR);      // no version and no date: not known to be new
    });
  }
  return function () {
    if (kept && env.now() - asked < 30 * 60000) return Promise.resolve(kept);
    if (asking) return asking;
    // A list that is broken is used as far as it goes, and never taken for the whole one
    var part = null, first = limited(10000, { cache: 'no-cache' }), look = limited(10000, { method: 'HEAD', cache: 'no-store' }), head = look.ask.catch(function () { return null; }).then(function (h) { look.done(); return h; });
    function read(r) {
      if (!r.ok) throw new Error('permits');
      var mark = !!r.headers.get('X-No-Signal'), day = LISTS.savedDay(r.headers) || '';
      return Promise.all([r.json(), mark || unmarked(r, head)]).then(function (x) {
        var got = readRules(x[0]), saved = !x[1] ? null : mark ? day : '';
        if (!got.whole) { if (got.list.length && (!part || got.list.length > part.list.length)) part = { list: got.list, saved: saved, stale: true }; throw new Error('permits'); }
        if (x[1] && kept && kept.saved === null) throw new Error('older');      // read with signal earlier in this visit: that one is the newer
        kept = { list: got.list, saved: saved, stale: false };
        if (x[1]) soon(); else asked = env.now();
      });
    }
    asking = first.ask.then(read).then(first.done, function () {
      // Not renewed: the copy on the device, or the one read before, and the page says so
      first.done(); soon();
      if (kept) { kept = { list: kept.list, saved: kept.saved, stale: true }; return; }
      var last = limited(3000, { cache: 'force-cache' });      // no AbortSignal.timeout: older browsers lack it, and would wait for ever
      return last.ask.then(read).then(function () { if (kept.saved === null) { kept = { list: kept.list, saved: null, stale: true }; soon(); } }).catch(function () { }).then(last.done);
    }).then(function () { asking = null; return kept || part || { list: null, saved: null, stale: true }; });
    return asking;
  };
}
// A point whose own roads are not here: its squares did not load ('lost'), or no square covers it ('off'). The roads of the square beside may still pass within a few
// metres and take it: such a leg looks complete and is not. bare: [at its start, at its end]
function bare(areas, pts, gone, legs) {
  var why = pts.map(function (p) {
    var mine = areas.filter(function (a) { return p[0] >= a.box[0] && p[0] <= a.box[2] && p[1] >= a.box[1] && p[1] <= a.box[3]; });
    return !mine.length ? 'off' : mine.every(function (a) { return gone.indexOf(a.id) >= 0; }) ? 'lost' : '';
  });
  legs.forEach(function (l, i) { if (l.ok && (why[i] || why[i + 1])) l.bare = [why[i], why[i + 1]]; });
  return legs;
}
if (typeof module !== 'undefined') module.exports = { F: F, closureList: closureList, bare: bare, givesWay: givesWay, unpack: unpack, join: join, solve: solve, areasFor: areasFor, judge: judge, sameRoad: sameRoad, crossings: crossings, lands: lands, spread: spread, access: access, openOn: openOn, closed: closed, stands: stands, whom: whom, rejudge: rejudge, crossed: crossed, followed: followed, seasons: seasons, cut: cut, about: about, calls: calls, readRules: readRules, dated: dated, stopped: stopped, ruled: ruled, winterGate: winterGate, plain: plain };
else (function () {
  importScripts('storage.js', 'permit-cells.js');
  var held = {}, early = null, net = null, had = '', MOST = 9;      // early: the square that was started ahead of a trip
  function load(a) {
    if (held[a.id]) return held[a.id];
    var url = new URL(layerFile(a, 'routes'), new URL('..', self.location.href)).href;
    held[a.id] = (a.from ? fetch(url) : fetch(url, { cache: 'no-cache' }).catch(function () { return fetch(url, { cache: 'force-cache' }); })).then(function (r) {
      if (!r.ok) throw new Error(a.id);
      return r.json();
    }).then(function (d) {
      if (!d.nodes) throw new Error(a.id);              // with no signal the offline worker hands out an empty layer for an area not saved
      return unpack(d);
    });
    held[a.id].catch(function () { delete held[a.id]; });
    return held[a.id];
  }
  function get(list) {
    return Promise.all(list.map(function (a) {
      var ahead = !!early && held[a.id] === early;        // it broke off while a point was still being picked: the trip asks once more itself
      return load(a).catch(function () { return ahead ? load(a) : null; }).catch(function () { return null; });
    })).then(function (got) {
      var ok = got.filter(Boolean), id = list.filter(function (a, i) { return got[i]; }).map(function (a) { return a.id; }).join();
      if (id !== had) { net = ok.length ? join(ok) : null; had = id; }
      Object.keys(held).forEach(function (k) { if (!list.some(function (a) { return a.id === k; })) delete held[k]; });
      return { net: net, missing: list.filter(function (a, i) { return !got[i]; }).map(function (a) { return a.name; }), gone: list.filter(function (a, i) { return !got[i]; }).map(function (a) { return a.id; }), date: ok.map(function (a) { return a.from; }).sort()[0] };
    });
  }
  var closures = closureList({ url: function () { return new URL('layers/permits.json', new URL('..', self.location.href)).href; }, fetch: function (u, o) { return fetch(u, o); }, online: function () { return navigator.onLine !== false; }, now: function () { return Date.now(); } });
  // The graph can take a detour through any of its squares. Check the
  // whole graph's coverage before treating its roads as available.
  var ruleCells, ruleTime = 0;
  function rulesFor(areas, preload) {
    if (!ruleCells || Date.now() - ruleTime >= 30 * 60000) {
      ruleTime = Date.now();
      ruleCells = self.PermitCells.create(new URL('..', self.location.href).href, function (h) {
        return readRules({ v: 1, count: 1, hikes: [h] }, true).whole;
      });
    }
    var scope = { boxes: areas.map(function (a) { return a.box; }), pad: 0.1 };
    var cells = ruleCells;
    // A speculative read must never request the country's whole list.
    if (preload) return cells.read(scope);
    return cells.read(scope).then(function (rows) {
      if (!rows) return closures();
      var checked = readRules({ v: 1, count: rows.length, hikes: rows }, true);
      var saved = cells.saved();
      return { list: checked.list, saved: saved, stale: !checked.whole || saved !== null };
    }).catch(function () {
      return cells.readSaved(scope).then(function (copy) {
        if (!copy || !copy.rows.length) return closures();
        var checked = readRules({ v: 1, count: copy.rows.length, hikes: copy.rows }, true);
        return checked.whole ? { list: checked.list, saved: copy.day, stale: true } : closures();
      }, closures);
    });
  }
  self.onmessage = function (m) {
    var q = m.data;
    if (q.warm) {
      if (navigator.onLine === false || navigator.connection && navigator.connection.saveData) return;
      early = load(q.warm);
      early.catch(function () {});
      rulesFor([q.warm], true).catch(function () {}).then(function () { if (ruleCells && ruleCells.saved() !== null) ruleCells = null; });      // read without signal: the trip asks for a newer index
      return;
    }
    var first = areasFor(q.areas, q.pts, 0.12), start = Date.now();
    if (q.line) {                       // a trip that is followed: is its line still free of the closures known today?
      var here = areasFor(q.areas, q.line, 0);
      Promise.all([here.length > MOST ? Promise.reject(new Error('long')) : get(here), rulesFor(here)]).then(function (r) {
        var g = r[0].net, had = r[1], ok = !!g && !!had.list, dates = q.dates || q.date;
        self.postMessage({ id: q.id, line: true, saved: ok ? had.saved : null, known: ok && !had.stale && had.saved === null && !r[0].missing.length, seasons: g ? seasons(g, q.kind, q.line, q.was, q.days) : null, on: ok ? followed(g, q.kind, q.line, q.across, dates, had.list) : {}, closures: ok ? about(g, dates) : {} });
      }).catch(function () { self.postMessage({ id: q.id, line: true, known: false, on: {}, closures: {} }); });
      return;
    }
    function answer(list) {
      return Promise.all([get(list), rulesFor(list)]).then(function (all) {
        var r = all[0], g = r.net, had = all[1];
        return { legs: g ? bare(q.areas, q.pts, r.gone, solve(g, q.kind, q.days || q.day, q.pts, q.straight, q.dates || q.date, had.list)) : null, closures: g && had.list ? about(g, q.dates || q.date) : null, stale: had.stale, saved: g && had.list ? had.saved : null, missing: r.missing, date: r.date, list: list };
      });
    }
    (first.length > MOST ? Promise.reject(new Error('long')) : answer(first)).then(function (r) {
      // No way inside those areas: a way round through the next ones may exist
      var more = areasFor(q.areas, q.pts, 0.6);
      if (r.legs && r.legs.some(function (l) { return l.ok === false && l.why !== 'far'; }) && more.length > r.list.length && more.length <= MOST) return answer(more);
      return r;
    }).then(function (r) { self.postMessage({ id: q.id, legs: r.legs, closures: r.closures, stale: r.stale, saved: r.saved, day: q.date, missing: r.missing, date: r.date, ms: Date.now() - start, areas: r.list.map(function (a) { return a.id; }) }); })
      .catch(function (e) { self.postMessage({ id: q.id, error: e.message === 'long' ? 'long' : 'failed' }); });
  };
})();
