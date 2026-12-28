/* Trailcheat: files for other apps and GPS units. A road or trail with the rules the records have for it, a planned trip, the recorded
   track and the visitor's markers, as GPX 1.1 or KML 2.2. Made on the device: nothing is sent.

     B.saveAs(doc)     asks "GPX or KML" and saves. doc: { file, title, name, desc, osm, points: [{ at, name }], tracks: [{ name, desc,
                       segs: [[[lng, lat, height or null, seconds or null], ...], ...] }], words (shown with the question), done (shown after) }

   What must stay: a gap in the map's lines stays a gap in the file; a route listed as closed to all is not saved; what is closed today, or
   to the machine picked under "What are you driving?", says so in its name, because many units show nothing else; every track carries its
   dates, limits and source and says that it is not the legal authority; lines that may be OpenStreetMap's carry the credit and the license. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.map) return;
  var map = B.map, LEGEND = window.LEGEND;
  function $(id) { return document.getElementById(id); }
  var COPIED = 'in December 2026';    // for an area whose files do not give the day yet (every area was first fetched in December 2026)
  var LAW = 'This is not the legal authority. Before you go, check the current motor vehicle use map, closure orders and signs. Gates, snow, washouts and new closures are not in this file.';
  var LAW_CH = 'This is not the legal authority. Before you go, check closures, warnings and signs. Snow, rockfall, washouts and new closures are not in this file.';
  var CREDITS = 'Lines simplified; every source, license and credit: trailcheat.com/sources (Utah trails: Utah Geospatial Resource Center (UGRC), CC BY 4.0, changed).';
  var OSM = '© OpenStreetMap contributors, Open Database License (ODbL) 1.0, opendatacommons.org/licenses/odbl/1-0/';

  // ---- Writing. Text can come from a shared trip link or an agency's record: only plain characters go in
  function esc(s) {
    return String(s === null || s === undefined ? '' : s).replace(/[\u0000-\u0008\u000b\u000c\u000e-\u001f\ufffe\uffff]/g, '')
      .replace(/[<>&"']/g, function (c) { return '&#' + c.charCodeAt(0) + ';'; });
  }
  function kmlText(s) { return esc(String(s || '').replace(/[<>]/g, ' ').replace(/ ?& ?/g, ' and ')); }     // Google Earth reads it as a web page
  function tag(name, s, how) { return s ? '<' + name + '>' + (how || esc)(s) + '</' + name + '>' : ''; }
  function deg(n) { return (+n).toFixed(6).replace(/\.?0+$/, ''); }
  function high(p) { return typeof p[2] === 'number' && isFinite(p[2]); }
  function gpx(d) {
    function at(p) { return ' lat="' + deg(p[1]) + '" lon="' + deg(p[0]) + '"'; }
    return '<?xml version="1.0" encoding="UTF-8"?>\n<gpx version="1.1" creator="Trailcheat" xmlns="http://www.topografix.com/GPX/1/1">\n' +
      '  <metadata>' + tag('name', d.name) + tag('desc', d.desc) +
      (d.osm ? '<copyright author="OpenStreetMap contributors"><year>' + new Date().getFullYear() + '</year><license>https://opendatacommons.org/licenses/odbl/1-0/</license></copyright>' : '') +
      '<time>' + new Date().toISOString() + '</time></metadata>\n' +
      (d.points || []).map(function (w) { return '  <wpt' + at(w.at) + '>' + tag('name', w.name) + '</wpt>\n'; }).join('') +
      (d.tracks || []).map(function (t) {
        return '  <trk>' + tag('name', t.name) + tag('desc', t.desc) + '\n' + t.segs.map(function (s) {
          return '    <trkseg>' + s.map(function (p) {
            var in_ = (high(p) ? '<ele>' + p[2] + '</ele>' : '') + (typeof p[3] === 'number' && isFinite(p[3]) ? '<time>' + new Date(p[3] * 1000).toISOString() + '</time>' : '');
            return '<trkpt' + at(p) + (in_ ? '>' + in_ + '</trkpt>' : '/>');
          }).join('') + '</trkseg>\n';
        }).join('') + '  </trk>\n';
      }).join('') + '</gpx>\n';
  }
  function kml(d) {
    function at(p) { return deg(p[0]) + ',' + deg(p[1]) + (high(p) ? ',' + p[2] : ''); }
    return '<?xml version="1.0" encoding="UTF-8"?>\n<kml xmlns="http://www.opengis.net/kml/2.2">\n<Document>' + tag('name', d.name, kmlText) + tag('description', d.desc, kmlText) +
      '\n  <Style id="line"><LineStyle><color>ff3d26d7</color><width>4</width></LineStyle></Style>\n' +
      (d.points || []).map(function (w) { return '  <Placemark>' + tag('name', w.name, kmlText) + '<Point><coordinates>' + at(w.at) + '</coordinates></Point></Placemark>\n'; }).join('') +
      (d.tracks || []).map(function (t) {
        var lines = t.segs.filter(function (s) { return s.length > 1; }).map(function (s) { return '<LineString><tessellate>1</tessellate><coordinates>' + s.map(at).join(' ') + '</coordinates></LineString>'; });
        return !lines.length ? '' : '  <Placemark>' + tag('name', t.name, kmlText) + tag('description', t.desc, kmlText) + '<styleUrl>#line</styleUrl>\n    ' +
          (lines.length > 1 ? '<MultiGeometry>' + lines.join('\n    ') + '</MultiGeometry>' : lines[0]) + '\n  </Placemark>\n';
      }).join('') + '</Document>\n</kml>\n';
  }
  // Garmin keeps 10,000 points of a track and drops the rest: a longer one becomes "part 1", "part 2". Always tracks, never routes:
  // a unit cuts a route to 200 points or works out its own way.
  var MOST = 10000;
  function inParts(tracks) {
    var out = [];
    (tracks || []).forEach(function (t) {
      var parts = [[]], room = MOST;
      t.segs.forEach(function (s) {
        for (var i = 0; i < s.length; i += MOST - 1) {             // the next piece starts on the last point of this one
          var piece = s.slice(i, i + MOST);
          if (i && piece.length < 2) break;
          if (piece.length > room) { parts.push([]); room = MOST; }
          parts[parts.length - 1].push(piece);
          room -= piece.length;
        }
      });
      parts.forEach(function (p, i) { out.push({ name: t.name + (parts.length > 1 ? ', part ' + (i + 1) : ''), desc: t.desc, segs: p }); });
    });
    return out;
  }
  function slug(s) {
    s = String(s || '');
    if (s.normalize) s = s.normalize('NFD').replace(/[\u0300-\u036f]/g, '');
    return s.toLowerCase().replace(/['’]/g, '').replace(/[^a-z0-9]+/g, '-').slice(0, 60).replace(/^-+|-+$/g, '');
  }

  // ---- Saving: iPhones and iPads get their share sheet ("Save to Files", or straight into an app), everything else a download
  function download(name, blob) {
    var a = document.createElement('a');
    a.href = URL.createObjectURL(blob);
    a.download = name;
    document.body.appendChild(a);
    a.click();
    setTimeout(function () { URL.revokeObjectURL(a.href); a.remove(); }, 30000);
  }
  function save(name, body, type, done) {
    var blob = new Blob([body], { type: type }), file = null;
    if (blob.size >= 4e6) done += ' It is ' + (blob.size / 1e6).toFixed(1) + ' MB: onX takes only files under 4 MB.';
    var apple = /iPhone|iPad|iPod/.test(navigator.userAgent) || (/Macintosh/.test(navigator.userAgent) && navigator.maxTouchPoints > 1);
    function plain() { download(name, blob); B.toast('Saved as ' + name + '. ' + done); }
    if (apple && navigator.share && navigator.canShare) {
      try { file = new File([blob], name, { type: type }); if (!navigator.canShare({ files: [file] })) file = null; } catch (e) { file = null; }
    }
    if (!file) { plain(); return; }
    navigator.share({ files: [file] }).then(function () { B.toast(name + ' is ready. ' + done); },
      function (e) { if (!e || e.name !== 'AbortError') plain(); });
  }

  // ---- The question: GPX or KML
  var bar = $('file-bar'), now = null, from = null;
  function close() { B.only(); if (from && from.isConnected && from.offsetParent) from.focus(); from = null; }
  B.bars.file = { hide: function () { bar.hidden = true; now = null; } };
  B.saveAs = function (doc) {
    from = document.activeElement;
    B.only('file');
    now = doc;
    $('file-name').textContent = doc.title || 'Save ' + doc.name;
    var snow = B.winterText(B.winter((doc.points || []).map(function (p) { return [p.at]; }).concat((doc.tracks || []).reduce(function (a, t) { return a.concat(t.segs); }, [])), doc.day || 'any')) ? 'Avalanche terrain in winter: the file says so first. ' : '';
    $('file-words').textContent = snow + (doc.words || '');
    $('file-words').hidden = !$('file-words').textContent;
    $('toast').hidden = true;             // an older message must not sit over the question
    bar.hidden = false;
    bar.scrollTop = 0;
    $('file-gpx').focus({ preventScroll: true });
  };
  // Winter avalanche ground: the first words of the file and of every track on it. A trip has a day; any other file can be used on another one
  function cold(d) {
    function first(desc, lines) { var f = B.winter(lines, d.day || 'any'), w = B.winterText(f, !d.day || d.ahead), now = B.winterText(f); if (w && w !== now && (desc || '').indexOf(now) === 0) desc = desc.slice(now.length).trim(); return !w || (desc || '').indexOf('Avalanche terrain in winter:') === 0 ? desc : w + ' ' + (desc || ''); }
    var all = (d.points || []).map(function (p) { return [p.at]; });
    (d.tracks || []).forEach(function (t) { all = all.concat(t.segs); t.desc = first(t.desc, t.segs); });
    d.desc = first(d.desc, all);
  }
  function pick(kind) {
    var d = now;
    if (!d) return;
    close();
    cold(d);
    d.tracks = inParts(d.tracks);
    var name = 'trailcheat-' + (slug(d.file || d.name) || 'map') + '.' + kind;
    if (kind === 'gpx') save(name, gpx(d), 'application/gpx+xml', d.done || 'Open it in Garmin, onX, Gaia, Avenza or any app that reads GPX.');
    else save(name, kml(d), 'application/vnd.google-earth.kml+xml', d.done || 'Open it in Google Earth, Avenza or any app that reads KML.');
  }
  $('file-gpx').addEventListener('click', function () { pick('gpx'); });
  $('file-kml').addEventListener('click', function () { pick('kml'); });
  $('file-close').addEventListener('click', close);
  bar.addEventListener('keydown', function (e) { if (e.key === 'Escape') { e.stopPropagation(); close(); } });

  // ---- What the record says about one piece, in the words of the popup (describe() in js/map.js: keep them in step)
  var RIDES = { motorcycle: 'dirt bikes', atv: 'ATVs', utv: 'UTVs over 50 in', car: 'jeeps and pickups', bicycle: 'bicycles' };
  function inSeason(v, d) {            // "06/16-09/14", or more than one: also over New Year
    return String(v || '').split(',').some(function (r) {
      var m = /^(\d\d)\/(\d\d)-(\d\d)\/(\d\d)$/.exec(r);
      if (!m) return false;
      var a = +m[1] * 100 + +m[2], b = +m[3] * 100 + +m[4];
      return a <= b ? d >= a && d <= b : d >= a || d <= b;
    });
  }
  function shutToAll(source, p) {      // why it cannot be saved, or ''
    if (source === 'roads_added' && (p.kind === 'closed' || /closed to (public )?motor vehicles/i.test(p.note || ''))) return 'The records list this road as closed';
    if (source === 'trails' && p.status === 'Closed') return (p.by || 'The agency') + ' lists this trail as closed';
    if (source.indexOf('mvum') === 0 && noDates(p) && !/\bopen to\b/i.test(p.rule || '')) return 'The motor vehicle use map data lists this route as open to none of the vehicles this map knows';
    return '';
  }
  var LISTED = ['jeep', 'atv', 'motorcycle'], ASKED = ['ask_sedan', 'ask_car', 'ask_utv', 'ask_atv', 'ask_motorcycle'];      // days it is listed, and days nobody is sure of (settle() in js/vehicles.js)
  function noDates(p) { return !LISTED.concat(ASKED).some(function (k) { return p[k]; }) && !p.wide && !p.undated && !p.nodates; }       // the rule can still say "open": the dates are missing, not refused
  var tapped = null;             // where the line was tapped: tells whose snowmobile trail it is
  function rules(source, p, ride, day, dayText) {      // { say: [sentences], flag: what the name must say, src: whose record, osm: may the line be OpenStreetMap's }
    var say = [], flag = '', src, osm = false, who = ride && RIDES[ride.kind], kind = ride && ride.kind;
    function limit(note) {
      if (!note) return;
      say.push('Limit: ' + note.replace(/\.$/, '') + '.');
      var street = /street-legal vehicles only/i.test(note);
      var by = B.closedNote(note, day, street ? 'car' : 'motorcycle');      // the narrowest machine: only dates can shut it out
      if (/not for motor vehicles/i.test(note)) { flag = 'not for motor vehicles'; return; }
      if (/closed to (public )?motor vehicles/i.test(note)) flag = 'closed to motor vehicles';      // on foot it may be open: said in the name, not refused
      else if (by === 'closed') flag = 'closed on ' + dayText;
      else if (street && kind !== 'car' && kind !== 'bicycle') flag = /^Park rule/.test(note) ? 'street-legal only, no ATVs or UTVs' : who ? 'not listed for ' + who : 'street-legal vehicles only';
      else if (who && kind !== 'bicycle' && ((kind !== 'motorcycle' && /motorcycles only/i.test(note)) || (kind !== 'atv' && /\bATVs only/i.test(note)) || B.closedNote(note, day, kind) === 'closed')) flag = 'not listed for ' + who;
      else if (who && B.closedNote(note, day, kind) === 'width') flag = 'width limit, a UTV may not fit';
      if (!by && ((street && kind !== 'car') || /no decision on record/.test(note))) by = 'unclear';
      if (by === 'unclear') { say.push('That limit is in the record\'s own words: ask the land manager whether it is open now.'); if (!flag) flag = 'has limits, read the notes'; }
    }
    if (source.indexOf('mvum') === 0) {
      var narrow = B.width50.indexOf(p.symbol) >= 0;
      src = 'Forest Service motor vehicle use map data';
      say.push(p.rule ? p.rule + '.' : '');
      if (p.differ) say.push(p.differ);
      if (noDates(p)) { say.push('The record gives no dates and no vehicles: ask the ranger district.'); flag = 'no dates in the record'; } else VEHICLES.words(p).forEach(function (w) { say.push(w[1] + ': ' + w[2] + '.'); });
      if (p.nodates) say.push('Open only part of the year by its rule, but the dates are not in the record. Ask the ranger district before you go.');
      if (p.state_ask) say.push(VEHICLES.stateWords(p));
      if (B.isRubicon(source, p)) say.push(B.RUBICON);
      if (flag) { /* nothing to compare */ } else if (!LISTED.concat(ASKED).some(function (k) { return inSeason(p[k], day); })) flag = 'closed on ' + dayText;
      else if (who && kind !== 'bicycle') {
        var v = kind === 'utv' ? !narrow && p.atv : p[kind === 'car' ? 'jeep' : kind], maybe = p['ask_' + kind];
        if (maybe && v && inSeason(v, day)) { /* listed that day; the state's season is another part of the year */ } else if (maybe) flag = inSeason(maybe, day) ? 'not certain for ' + who + ', read the notes' : 'closed to ' + who + ' on ' + dayText;
        else if (!v) flag = 'not open to ' + who;
        else if (!inSeason(v, day)) flag = 'closed to ' + who + ' on ' + dayText;
      } else if (!who && inSeason(p.state_ask, day) && !LISTED.some(function (k) { return inSeason(p[k], day); })) flag = 'not certain on ' + dayText + ', read the notes';
    } else if (source === 'snow_trails') {
      src = 'Forest Service or state snowmobile trail records';
      var made = B.snowFrom(p, tapped);          // a state's own line: its maker, season and page
      if (made) {
        src = made.by;
        say.push('Snowmobile trail, over snow only. Season: ' + made.season + ' ' + B.SNOW_CHECK + ' ' + made.url);
      } else say.push('Snowmobile trail, over snow only. Grooming, snow depth and closures are not known: ask the ranger district.');
      if (who) flag = 'over snow only';
    } else if (/^ON/.test(p.src || '')) {
      window.ONTARIO.lines(source, p).forEach(function (r) { say.push(r[0] + ': ' + r[1].replace(/\.$/, '') + '.' + (r[2] ? ' ' + r[2] : '')); });
      osm = p.src === 'ONO';
      if (source === 'roads_added' && (p.kind === 'closed' || p.kind === 'unclear')) flag = p.kind === 'closed' ? 'closed' : 'limits on record';
      else if (/Closed/.test(p.note || '')) flag = 'motor season: read the notes';
    } else if (/^CH/.test(p.src || '')) {
      B.swiss(source, p).forEach(function (r) { say.push(r[0] + ': ' + r[1].replace(/\.$/, '') + '.'); });
      if (/^(Alpine|Via)/.test((source === 'trails' ? p.use : p.hike) || '')) flag = 'experts only';
      if (/closed/i.test(p.note || '')) flag = 'closed';
      else if (!flag && who && source === 'trails') flag = 'no vehicles on record';
    } else {
      osm = p.src ? p.src === 'O' || p.src === 'T' || !!p.nameby || !!p.differs : !(source === 'roads_added' && (p.kind === 'unclear' || p.kind === 'open') && !p.open && !p.off && !p.differs && !p.also && !p.part && !p.nameby);      // T: some names on those lines are OpenStreetMap's
      src = p.src ? '' : osm ? 'Forest Service, BLM, state, USGS and OpenStreetMap records, put together: this map does not keep which of them drew this line' : 'Forest Service road records';
      if (source === 'roads_added') {
        var label = (LEGEND[{ main: 'roadMain', open: 'roadOpen', unclear: 'roadUnclear' }[p.kind]] || LEGEND.roadOther).label;
        var shutNow = p.open && B.closedWords(p.note, { day: day, text: dayText });
        say.push('Status: ' + (p.open ? 'BLM lists it as open to all motor vehicles' + (/only vehicles \d+ inches/i.test(p.note || '') ? ' that fit its width limit' : '') + (shutNow ? ', but ' + shutNow : '') : B.VIA[p.via] ? 'Part of a route BLM lists as open' + (p.via === 'B' ? ', but no record for this piece' : ', but not listed open here') : label) + '.');
        if (B.VIA[p.via]) { say.push(B.VIA[p.via]); if (p.via !== 'B') flag = 'not on BLM land here, not listed'; }
        if (p.off) { say.push('On this BLM ground motor vehicles may use only the routes on BLM\u2019s list, and this one is not on it. Ask BLM before you drive it.'); flag = 'not on BLM\u2019s list'; }
        if (p.differs) { say.push('Records differ: OpenStreetMap marks it closed or private. Check the signs and ask the land manager.'); flag = flag || 'records differ, may be closed'; }
        if (p.kind !== 'main' && !p.open && !B.VIA[p.via]) say.push('No record here says that the public may use it. It may be private or cross private land: ask first.');
        if (p.state) say.push('Idaho Parks and Recreation (trails.idaho.gov) lists it as: ' + p.state + '.');
        if (p.differ) say.push(p.differ);
        limit(p.note);
      } else if (p.shut) {
        say.push('Its name says closed or abandoned. Do not count on it: ask the land manager.');
        limit(p.note);
        flag = 'its name says closed or abandoned';
      } else if (p.wilderness) {
        say.push('In wilderness: foot and horse only. No motor vehicles or bicycles.');
        limit(p.note);
        if (who) flag = 'no motor vehicles or bicycles';
      } else {
        say.push(LEGEND[p.motor ? p.unsure || p.about === window.BCM.BY_NAME ? 'trailMotorName' : 'trailMotor' : 'trailOther'].label + '.');
        if (p.rating) say.push('BLM rating: ' + p.rating + '.');
        if (p.vehicle === '4x4 route') say.push('El Dorado County calls it a 4-wheel drive route. No vehicle classes or dates are listed. Not a legal statement: check county rules.', B.RUBICON);
        else if (p.vehicle) say.push('Trail class in its inventory: ' + p.vehicle + '. Inventory status: ' + (p.status || 'not given') + '. No dates or width limits are listed.');
        if (p.vehicle && p.status !== 'Open') flag = 'not confirmed open';
        var state = p.by || /^State record/.test(p.note || '');      // only the state has it: no listing by BLM
        if (p.use && !p.state) say.push((/^OpenStreetMap/.test(p.by || '') ? 'Mapped as' : p.unsure || /^Bureau of Land Management/.test(p.by || '') ? 'Recorded as' : p.by ? 'The state lists it as' : state ? 'Only the state’s record says motor vehicles are allowed. Recorded as' : B.VIA[p.via] ? 'BLM lists the route as' : 'BLM lists it as') + ': ' + p.use + '.');
        if (p.state) say.push('Idaho Parks and Recreation (trails.idaho.gov) lists it as: ' + p.state + '.');
        if (p.differ) say.push(p.differ);
        var fitsNote = B.useFits(p);
        var yes = B.listedWords(p, { day: day, text: dayText });
        if (/^Idaho Parks/.test(p.by || '')) { /* said above, in its own words */ }
        else if (p.motor && p.use && !B.VIA[p.via]) say.push('Motorcycles: ' + (/ATVs only/i.test(p.note || '') ? 'not said, ask' : /street-legal vehicles only/i.test(p.note || '') ? (yes === 'listed' ? 'listed if street legal' : yes) : p.use === 'Not for motor vehicles' || /not for motor vehicles/i.test(p.note || '') ? 'not listed' : yes) + '. ATVs: ' + (fitsNote === 'ATV trail' || fitsNote === 'UTV trail' || fitsNote === 'All vehicles' ? yes : 'not listed') + '. UTVs: ' + (B.utvWidth(p) ? yes + B.utvWidth(p) : fitsNote === 'UTV trail' || fitsNote === 'All vehicles' ? yes : fitsNote === 'ATV trail' ? 'not listed, ask about width' : 'not listed') + '.');
        else if (p.motor && !p.use) say.push('The record does not say which vehicles.');
        if (p.motor && B.VIA[p.via]) { say.push(B.VIA[p.via]); flag = flag || 'not on BLM land here, not listed'; }
        limit(p.note);
        if (p.motor) say.push('Ask the ' + (state ? 'land manager' : 'BLM office') + ' for current rules, seasons and vehicle width.');
        if (p.by) {
          say.push(p.by + ': for information only, it does not prove the trail is open.');
        }
        if (state && p.motor && !flag) flag = p.listed ? 'permit needed, may have moved' : 'not confirmed open';      // a GPS may show the name alone
        if (p.motor && !p.use && !p.vehicle && !flag) flag = 'vehicles not listed';
        if (!flag && who && kind !== 'bicycle') {
          var fits = { motorcycle: ['Motorcycle single track', 'ATV trail', 'UTV trail', 'All vehicles'], atv: ['ATV trail', 'UTV trail', 'All vehicles'], utv: ['UTV trail', 'All vehicles'], car: ['All vehicles', 'Street-legal'] }[kind];
          var classes = { motorcycle: ['Motorcycle', 'Trials Bike'], atv: ['Quad'], utv: ['Side By Side'], car: ['4-Wheel Drive'] }[kind];      // as in js/ride.js
          if (!p.motor || (fits.indexOf(p.use) < 0 && classes.indexOf(p.vehicle) < 0)) flag = 'not listed for ' + who;
        }
      }
    }
    var doubt = B.doubted(source, p);           // Idaho Parks' record against the agency's, as in the popup and in green or dashed
    if (doubt) {
      say.push(B.doubtWords(source, p));
      if (!flag && kind !== 'bicycle' && (!who || doubt.indexOf({ car: 'c', motorcycle: 'm', atv: 'a', utv: 'u' }[kind]) >= 0)) flag = 'not confirmed open';
    }
    if (p.differ && !p.state && !p.said) say.push('Sources disagree. ' + p.differ);
    if (p.about) say.push('Know first: ' + p.about);
    return { say: say.filter(Boolean), flag: flag, src: src, osm: osm };
  }
  function from_(source, lines) {     // who drew the pieces of one track, and the day each was copied
    var said = [];
    lines.forEach(function (x) {
      var p = x.props, mid = x.line[x.line.length >> 1], day = B.copied(source, p.src, { lng: mid[0], lat: mid[1] });
      var s = p.src === 'H' ? 'a short piece ' + B.who.H : (B.who[p.src] || rules(source, p, null, 101, '').src) + ', copied ' + (day ? 'on ' + day : COPIED);
      if (said.indexOf(s) < 0) said.push(s);
    });
    var p = lines[0].props, note = /^(BLM|State record): /.exec(p.note || ''), rule = /^(CH|ON)/.test(p.src || '') ? '' : p.by || (note ? (note[1] === 'BLM' ? 'BLM' : 'the state') : p.motor || p.use || p.rating ? 'BLM' : '');
    var same = lines.every(function (x) { return x.props.src && (B.who[x.props.src] === rule || (rule === 'the state' && x.props.src.length === 2)); });
    return 'Source: ' + said.join('; ') + '.' + (rule && !same ? ' Vehicles and limits: ' + rule + (note || p.by ? '' : ' records') + '.' : '');
  }

  // ---- The whole road or trail: every piece of that name that belongs to the one tapped
  var FAR = 1609;          // the same name goes on after a gap of up to a mile; another number is another route, also where they meet
  function flat(at) { var k = 111320 * Math.cos(at[1] * Math.PI / 180); return function (p, q) { return Math.hypot((p[0] - q[0]) * k, (p[1] - q[1]) * 110950); }; }
  function gap(a, b, m) {              // from the ends of each to the points of the other
    var d = Infinity;
    [[a, b], [b, a]].forEach(function (x) {
      [x[0][0], x[0][x[0].length - 1]].forEach(function (e) { for (var i = 0; i < x[1].length; i++) d = Math.min(d, m(e, x[1][i])); });
    });
    return d;
  }
  function together(all, first, m) {
    var mine = [first], rest = all.filter(function (x) { return x !== first; });
    for (var i = 0; i < mine.length; i++) {
      rest = rest.filter(function (x) {
        var d = gap(mine[i].line, x.line, m), a = mine[i].props.id, b = x.props.id;
        if (d > FAR || (a && b && a !== b)) return true;
        mine.push(x);
        return false;
      });
    }
    return { mine: mine, rest: rest };
  }
  B.line.whole = function (source, props, at) {      // js/offline.js: the box goes round the whole of it
    if (!WORD[source]) return [];
    var all = B.line.pieces(source, props), n = B.line.nearest(all.map(function (x) { return x.line; }), at);
    if (n < 0) return [];
    return (B.line.key(props) ? together(all, all[n], flat(at)).mine : [all[n]]).map(function (x) { return x.line; });
  };
  function once(lines) {               // two areas can both bring a line that crosses their edge
    var seen = {};
    return lines.filter(function (l) {
      var f = l.map(function (p) { return p[0].toFixed(5) + ',' + p[1].toFixed(5); }), k = f.join(' '), r = f.reverse().join(' ');
      if (seen[k] || seen[r]) return false;
      return (seen[k] = true);
    });
  }
  var WORD = { mvum_roads: 'Road', mvum_trails: 'Trail', trails: 'Trail', roads_added: 'Road', snow_trails: 'Snowmobile trail' };
  function build(source, c) {
    tapped = c.lngLat;
    var at = [c.lngLat.lng, c.lngLat.lat], all = B.line.pieces(source, c.props), n = B.line.nearest(all.map(function (x) { return x.line; }), at);
    if (n < 0) return { no: 'That line is not loaded any more. Tap it again.' };
    var first = all[n], why = shutToAll(source, first.props), word = WORD[source], m = flat(at);
    if (why) return { no: why + ', so it cannot be saved.' };
    if (source === 'roads_added' && !B.line.key(first.props) && first.props.kind === 'other') {
      var on = B.ask(map.project(c.lngLat), ['lots-fill', 'land-fill'].filter(function (id) { return map.getLayer(id); }));
      if (on.some(function (f) { return f.properties.private === true || f.properties.kind === 'Private land'; })) return { no: 'This road has no name or number and is on ground recorded as private, so it cannot be saved.' };
    }
    var ride = B.ride && B.ride(), t = new Date(), todayDates = B.daysAt([at]);
    var day = (ride && ride.picked || todayDates[0]).split('-');
    function text(d) { return d.toLocaleDateString('en-US', { month: 'short', day: 'numeric', year: 'numeric' }); }
    var dayText = text(new Date(+day[0], +day[1] - 1, +day[2])), dayNumber = +day[1] * 100 + +day[2];
    var found = B.line.key(first.props) ? together(all, first, m) : { mine: [first], rest: [] };
    var open = found.mine.filter(function (x) { return !shutToAll(source, x.props); }), shut = found.mine.length - open.length;
    var plain = B.line.named(first.props), called = plain && plain !== first.props.id ? plain : (first.props.id ? word + ' ' + first.props.id : word + ' near ' + at[1].toFixed(4) + ', ' + at[0].toFixed(4));
    var words = [], more = [], ends = {}, osm = false;
    if (shut) more.push('Pieces listed as closed are left out.');
    if (found.rest.length) more.push('Other pieces of the same name, more than a mile off or with another number, are not in the file.');
    open.forEach(function (x) { [x.line[0], x.line[x.line.length - 1]].forEach(function (e) { ends[B.edge(source, e)] = true; }); });
    if (ends.waiting) more.push('It reaches an area of the map that is not loaded, so the file may stop there. To get the rest, move the map that way and save it again.');
    else if (ends.off) more.push('It reaches the edge of this map, so the file may stop there.');
    if (c.hiddenRoute) more.push('A motor vehicle route (MVUM) runs here too: its rule and dates decide, not this record.');
    else if (!/^(CH|ON)/.test(first.props.src || '') && (source === 'roads_added' || source === 'trails')) more.push('Only this record was read: a motor vehicle use map (MVUM) may close part of it.');
    var groups = {}, order = [], law = /^(CH|ON)/.test(first.props.src || '') ? LAW_CH : LAW;
    open.forEach(function (x) {        // pieces with the same record make one track; another date or limit is another track
      var p = x.props, k = JSON.stringify([p.id, p.symbol, p.rule, p.car, p.jeep, p.wide, p.undated, p.atv, p.motorcycle, p.kind, p.note, p.use, p.hike, p.by, p.motor, p.wilderness, p.rating, p.vehicle, p.status, p.open, p.off, p.differs, p.via, p.nodates, p.about, p.uses, p.org, p.park, p.mnr, p.line, p.bars, p.differ, p.ebike,
        p.listed, p.state, p.said, p.shut, p.nameby, p.motor && !p.by && p.src === 'O', p.ask_car, p.ask_utv, p.ask_atv, p.ask_motorcycle, p.ask_sedan, p.state_ask, p.state_trail, p.state_off]);      // all that rules() reads: one piece speaks for its whole track
      if (!groups[k]) { groups[k] = { props: p, lines: [] }; order.push(k); }
      groups[k].lines.push(x);
    });
    var tracks = order.map(function (k) {
      var g = groups[k], r = rules(source, g.props, ride, dayNumber, dayText), osmToo = g.lines.some(function (x) { return rules(source, x.props, null, dayNumber, dayText).osm; }), left = once(g.lines.map(function (x) { return x.line; })), segs = [];
      while (left.length) segs.push(B.line.chain(left.shift().slice(), left, 0.01));       // joined only where they share a point, never across a gap
      var points = g.lines.reduce(function (all, x) { return all.concat([x.line[0], x.line[x.line.length - 1]]); }, []);
      B.daysAt(points).forEach(function (date) {
        var parts = date.split('-'), label = text(new Date(+parts[0], +parts[1] - 1, +parts[2]));
        var today = rules(source, g.props, ride, VEHICLES.number(date), label);
        if (today.flag && today.flag !== r.flag) r.flag = today.flag + (r.flag ? '; ' + r.flag : '');
      });
      osm = osm || osmToo;
      var drives = B.permits && B.permits.motor(source, g.props), asks = B.permits && (source === 'trails' || drives) && !/^CH/.test(g.props.src || '');      // js/permits.js
      var hike = !asks ? [] : c.noPermits ? [drives ? B.permits.lostRide : B.permits.lost] : B.permits.said(g.props, segs, source, ride && ride.picked);
      var state = asks && !c.noPermits ? B.permits.state(g.props, segs, source) : [];
      if (hike.length) r.flag = (r.flag ? r.flag + '; ' : '') + (c.noPermits ? 'permits not checked' : 'permit, fee or closure, read the notes');
      if (r.flag && words.indexOf(r.flag) < 0) words.push(r.flag);
      return { name: (asks && B.permits.closedGround(segs, ride && ride.picked) ? 'CLOSED GROUND: ' : '') + called + (g.props.id && called.indexOf(g.props.id) < 0 ? ' ' + g.props.id : '') + (r.flag ? ' (' + r.flag + ')' : ''), segs: segs,
        desc: hike.concat(r.say, state, more, [from_(source, g.lines) + ' Saved ' + text(t) + ' from trailcheat.com.', CREDITS, osmToo ? OSM + '.' : '', law]).filter(Boolean).join(' ') };
    });
    if (tracks.length > 1) tracks.forEach(function (k, i) { k.name += ', section ' + (i + 1); });
    var miles = 0, pieces = 0;
    tracks.forEach(function (k) { pieces += k.segs.length; k.segs.forEach(function (s) { for (var i = 1; i < s.length; i++) miles += B.math.metres(s[i - 1], s[i]) / 1609.344; }); });
    return { file: called + (first.props.id && called.indexOf(first.props.id) < 0 ? ' ' + first.props.id : ''), name: called, title: 'Save ' + called, osm: osm, tracks: tracks, desc: tracks.length === 1 ? tracks[0].desc : 'Each part has its own dates and limits: read them. ' + (osm ? OSM + '. ' : '') + law,
      words: (B.units.metric ? B.units.distance(miles * 1609.344, 1) : (miles < 0.1 ? 'Under 0.1' : miles.toFixed(1)) + ' miles') + (pieces > 1 ? ' in ' + pieces + ' pieces, with the gaps left open (some apps draw a line across)' : '') + '. ' +
        (words.length ? 'Part or all of it: ' + words.join('; ') + '. ' : '') + more.join(' ') + (more.length ? ' ' : '') + 'The file carries the rules and the source, but it is not the legal authority: check signs and closures.' };
  }
  function run(c) {
    var hidden = B.layers && c.source.indexOf('mvum') < 0 ? B.layers.hiddenAt(c.lngLat) : [];
    c.hiddenRoute = hidden.some(function (x) { return x.source.indexOf('mvum') === 0; });
    function ready() {
      var d = build(c.source, c);
      if (d.no) B.toast(d.no, true); else B.saveAs(d);
    }
    if (c.source === 'snow_trails' || /^CH/.test(c.props.src || '') || !B.permits) { ready(); return; }
    if (!B.permits.ready()) B.toast('Looking for permit and closure rules\u2026');
    B.permits.load().then(ready, function () { c.noPermits = true; ready(); });
  }
  [['Save this road', /road/], ['Save this trail', /trail/]].forEach(function (a) {
    B.actions.push({ icon: 'save', label: a[0], show: function (c) { return !!WORD[c.source] && a[1].test(c.source); }, run: run });
  });
})();
