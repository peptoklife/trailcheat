// Reads a typed or pasted position. A position must never land somewhere else in silence: every way the text can be read is tried,
// and only one that is inside the map counts. Two different ones, or none that makes sense: { unclear: true }, and Search goes nowhere.
//   COORDS.read(text, inside) -> null: not a position, look for names
//                                { lat, lng, how }: the position. how: what was guessed ('west', 'longitude first', 'Ost, east'), for the words of the row
//                                { unclear: true }: looks like a position, not understood
// inside(c) says whether a spot is on the map (inArea() in js/map.js). Test: node tools/test_coords.js
(function (root) {
  'use strict';
  function plain(text) {
    return ' ' + text.normalize('NFC').replace(/[\u200b-\u200f\u202a-\u202e\u2060\u2066-\u2069\ufeff]/g, '').replace(/\s+/g, ' ')
      .replace(/(\d)\u2212(?=\d)/g, '$1 -').replace(/[\u2010-\u2015\u2212\ufe63\uff0d]/g, '-').replace(/[\u00ba\u02da]/g, '\u00b0')
      .replace(/[\u2033\u201c\u201d\u201e\u201f\u02ba\u00ab\u00bb]/g, '"').replace(/[\u2032\u2018\u2019\u201a\u201b\u02b9\u02bc\u00b4`]/g, "'").replace(/''/g, '"')
      .replace(/^ ?geo:/i, ' ').replace(/[()[\]{}]/g, ' ')
      .replace(/(\d) ?(?:degrees?|degr\u00e9s?|deg|grad)(?![a-z])\.?/gi, '$1\u00b0').replace(/(\d) ?(?:minuten?|minutes?|min)(?![a-z])\.?/gi, "$1'").replace(/(\d) ?(?:sekunden?|secondes?|seconds?|sec|sek)(?![a-z])\.?/gi, '$1"')
      .replace(/(\d) ?d ?(\d+(?:[.,]\d+)?) ?m(?: ?(\d+(?:[.,]\d+)?) ?s(?![a-df-mo-rt-vx-z]))?(?![a-df-mo-rt-vx-z])/gi, function (all, d, m, s) { return d + '\u00b0' + m + "'" + (s ? s + '"' : ''); })
      .replace(/(^|[^a-z\u00e0-\u00ff])(north|nord|norte)(?![a-z\u00e0-\u00ff])/gi, '$1N').replace(/(^|[^a-z\u00e0-\u00ff])(south|s\u00fcd|sud|sur)(?![a-z\u00e0-\u00ff])/gi, '$1S')
      .replace(/(^|[^a-z\u00e0-\u00ff])(east|est|ost|este)(?![a-z\u00e0-\u00ff])/gi, '$1E').replace(/(^|[^a-z\u00e0-\u00ff])(west|ouest|oeste)(?![a-z\u00e0-\u00ff])/gi, '$1W') + ' ';
  }

  // Switzerland's own grid, as on its paper maps: 2 600 000 / 1 200 000, or the older 600 000 / 200 000. swisstopo's published formula, good to about a meter.
  function swiss(s) {
    var m = s.replace(/(\d)[' ](?=\d{3}(?!\d))/g, '$1').match(/^ *(?:E ?[:=]? ?)?(\d{6,7}(?:\.\d+)?)(?: ?[,;\/|] ?| )(?:N ?[:=]? ?)?(\d{5,7}(?:\.\d+)?) *$/i);
    if (!m) return null;
    var e = +m[1], n = +m[2];
    if (e >= 2e6 && n >= 1e6) { e -= 2e6; n -= 1e6; }
    if (e < 480000 || e > 840000 || n < 70000 || n > 300000) return null;
    var y = (e - 600000) / 1e6, x = (n - 200000) / 1e6;
    return { lng: (2.6779094 + 4.728982 * y + 0.791484 * y * x + 0.1306 * y * x * x - 0.0436 * y * y * y) * 100 / 36,
      lat: (16.9023892 + 3.238272 * x - 0.270978 * y * y - 0.002528 * x * x - 0.0447 * y * y * x - 0.0140 * x * x * x) * 100 / 36, how: 'Swiss grid' };
  }

  // The text as a list of numbers with their marks, letters and dividers. comma: what a comma between two digits is here, '.' or ';'
  function tokens(s, comma) {
    var out = [], last = null, m, find = /(\d+(?:\.\d+)?)|([\u00b0'"])|([NSEWO])|([-+])|([,;\/|])|([.:])|( )|./g, at;
    s = s.replace(/(\d),(?=\d)/g, comma === '.' ? '$1.' : '$1;');
    if ((s.match(/\d+(?:\.\d+)?/g) || []).length === 2) s = s.replace(/(\d)-(?=\d)/, '$1 -');       // "44.8-118.4": a minus, not a joining hyphen
    while ((m = find.exec(s))) {
      at = m.index;
      if (m[1]) { last = { n: m[1], mark: '', sign: 0 }; out.push(last); }
      else if (m[2]) { if (!last || last.mark || !/[\d ]/.test(s[at - 1]) || out[out.length - 1] !== last) return null; last.mark = m[2]; }
      else if (m[3]) out.push({ letter: m[3], glued: /[\d\u00b0'".]/.test(s[at - 1]) ? 1 : /[\d]/.test(s[at + 1]) ? 2 : 0 });
      else if (m[4]) {
        var before = s[at - 1], after = s[at + 1];
        if (m[4] === '-' && /[\d\u00b0'"]/.test(before) && /[\dNSEWO]/.test(after)) { if (/[NSEWO]/.test(after)) out.push({ cut: 1 }); }       // 44-48-35: only joins
        else if (m[4] === '-' && /[NSEWO]/.test(before) && out.length > 1 && /\d/.test(after) && out[0].n) out.push({ cut: 1 });              // 44.8N-118.4W
        else if (m[4] === '-' && before === ' ' && after === ' ' && last) out.push({ cut: 1 });                                         // 44.8 - 118.4
        else if (/\d/.test(after) || after === ' ' && /\d/.test(s[at + 2])) out.push({ sign: m[4] === '-' ? -1 : 1 });
        else return null;
      } else if (m[5]) out.push({ cut: 1 });
      else if (m[6]) { if (m[6] === ':' ? !/\d/.test(s[at + 1]) || !/\d/.test(s[at - 1]) : /\d/.test(s[at + 1])) return null; }                     // 44:48:35, "7.5 E."
      else if (!m[7]) return null;
    }
    while (out.length && out[out.length - 1].cut) out.pop();
    return out;
  }

  // One half: up to three numbers, degrees, minutes, seconds. null: it is not an angle
  function angle(parts) {
    if (!parts.length || parts.length > 3) return null;
    var v = 0;
    for (var i = 0; i < parts.length; i++) {
      var p = parts[i], x = +p.n;
      if (p.mark && p.mark !== '\u00b0\'"'[i] || i && p.sign || i < parts.length - 1 && p.n.indexOf('.') >= 0 || i && x >= 60) return null;
      v += x / [1, 60, 3600][i];
    }
    return { v: v, sign: parts[0].sign, marked: parts.some(function (p) { return p.mark; }), n: parts.length };
  }

  // Every way to read the list: [{ lat, lng, how }]
  function readings(list) {
    var nums = [], letters = [], cuts = [], sign = 0, ok = true;
    list.forEach(function (t) {
      if (t.n) { nums.push({ n: t.n, mark: t.mark, sign: sign }); sign = 0; }
      else if (sign) ok = false;
      else if (t.sign) sign = t.sign;
      else if (t.letter) letters.push({ l: t.letter, at: nums.length, glued: t.glued });
      else if (nums.length) { if (cuts[cuts.length - 1] !== nums.length) cuts.push(nums.length); }
      else ok = false;
    });
    if (!ok || sign || nums.length < 2 || nums.length > 6 || letters.length > 2 || cuts.length > 1) return [];
    var split = 0, ends = nums.length, choose = function (i) { if (split && split !== i) ok = false; split = i; };
    if (cuts.length && cuts[0] < ends) choose(cuts[0]);
    letters.forEach(function (l) { if (l.at && l.at < ends) choose(l.at); });
    nums.forEach(function (n, i) { if (i && (n.mark === '\u00b0' || n.sign)) choose(i); });
    var free = !split;
    if (free) { if (ends % 2) return []; split = ends / 2; }
    if (!ok) return [];
    var a = angle(nums.slice(0, split)), b = angle(nums.slice(split));
    if (!a || !b || a.n !== b.n && !a.marked && !b.marked && !letters.length) return [];
    // which letter belongs to which half: [first, second], every way that is possible
    var ways = [];
    if (!letters.length) ways.push(['', '']);
    else if (letters.length === 2) {
      if (letters[0].at === letters[1].at || !(letters[0].at === 0 && letters[1].at === split || letters[0].at === split && letters[1].at === ends)) return [];
      ways.push([letters[0].l, letters[1].l]);
    } else {
      var only = letters[0];
      if (!only.at) ways.push([only.l, '']);
      else if (only.at === ends) ways.push(['', only.l]);
      else {
        if (only.glued !== 2) ways.push([only.l, '']);
        if (only.glued !== 1) ways.push(['', only.l]);
      }
    }
    var out = [];
    ways.forEach(function (w) {
      var kinds = w.map(function (l) { return !l ? '' : /[NS]/.test(l) ? 'y' : 'x'; });
      if (kinds[0] && kinds[0] === kinds[1]) return;
      var known = kinds[0] || kinds[1];
      [false, true].forEach(function (swap) {                   // swap: the longitude stands first
        if (known && swap !== (kinds[0] === 'x' || kinds[1] === 'y')) return;
        var y = swap ? b : a, x = swap ? a : b, ly = w[swap ? 1 : 0], lx = w[swap ? 0 : 1];
        if (y.v > 90 || x.v > 180) return;
        var lat = both(y, ly === 'N' ? 1 : ly === 'S' ? -1 : 0), lngs = lx === 'O' ? [both(x, 1), both(x, -1)] : [both(x, lx === 'E' ? 1 : lx === 'W' ? -1 : 0)];      // O: Ost is east, ouest is west
        if (lat === null) return;
        lngs.forEach(function (lng) {
          if (lng === null) return;
          out.push({ lat: lat, lng: lng, how: swap && !known ? 'longitude first' : lx === 'O' ? lng < 0 ? 'ouest, west' : 'Ost, east' : '' });
          if (!lx && !x.sign && lng) out.push({ lat: lat, lng: -lng, how: swap && !known ? 'longitude first, west' : 'west' });      // a forgotten minus: nearly all of this map is west of Greenwich
        });
      });
    });
    return out;
  }
  function both(a, way) {                                       // the sign and the letter must not speak against each other. "118.4 W" and "-118.4 W" are one
    if (way && a.sign && a.sign !== way) return null;
    return a.v * (way || a.sign || 1);
  }

  function read(text, inside) {
    if (!/\d/.test(text) || text.length > 160) return null;
    var labels = [], s = plain(text).replace(/(^|[^a-z])(latitude|breite|lat|longitude|l\u00e4nge|long|lng|lon)\b ?\.? ?[:=]?/gi, function (all, before, word) { labels.push(/^(lat|br)/i.test(word) ? 'y' : 'x'); return before + ' '; })
      .replace(/^ ?(?:gps|wgs ?84|coordinates|coords|koordinaten|coordonn\u00e9es) ?:? ?/i, ' ');
    if (!/^[\s\d.,;:\/|+\-\u00b0'"NSEWO]+$/i.test(s)) return null;
    s = s.toUpperCase();
    var count = (s.match(/\d+(?:\.\d+)?/g) || []).length;
    if (count < 2 || /^ *\d+[NSEWO]\d+ *$/.test(s) || !labels.length && /^ *\d{1,4}(?:[-\/]\d{1,4})+ *$/.test(s)) return null;      // "46N10" and "140/141" are road numbers
    var sure = labels.length > 0 || /[\u00b0"]|\d'|\d[.,]\d{3}/.test(s), grid = swiss(s);
    if (grid) return inside(grid) ? grid : { unclear: true };
    var ways = [], tidy = s.replace(/ +([,;])/g, '$1');
    (/\d,\d/.test(s) ? ['.', ';'] : [';']).forEach(function (comma) {
      var list = tokens(tidy, comma);
      if (list) ways = ways.concat(readings(list));
    });
    if (labels.length) {
      if (labels.length !== 2 || labels[0] === labels[1]) return { unclear: true };
      ways = ways.filter(function (c) { return /longitude first/.test(c.how) === (labels[0] === 'x'); }).map(function (c) { return { lat: c.lat, lng: c.lng, how: /west/.test(c.how) ? 'west' : '' }; });
    }
    if (/^ *\d+,\d+ *$/.test(s) && !labels.length) return { unclear: true };      // "46,7": half of a number with a comma, or 46 and 7
    var good = [];
    ways.forEach(function (c) { if (inside(c) && !good.some(function (g) { return Math.abs(g.lat - c.lat) + Math.abs(g.lng - c.lng) < 1e-9; })) good.push(c); });
    if (good.length === 1) return good[0];
    if (good.length || !ways.length) {
      var street = !sure && /^[ \d]+[NSEWO]?[ \d]+[NSEWO]? *$/.test(s) && /\d{3}/.test(s) && !/\d{6}/.test(s);      // "300 E 400 S", "100 200"
      return street ? null : { unclear: true };
    }
    return ways[0];                                             // understood, and not on this map
  }
  root.COORDS = { read: read };
  if (typeof module !== 'undefined' && module.exports) module.exports = root.COORDS;
})(typeof window !== 'undefined' ? window : {});
