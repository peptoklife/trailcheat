/* Trailcheat: outside the United States. Most layers and live services on this map are American. In another country the panel says so
   beside each of them, the legend uses that country's words, and a note on the map names every such layer that is switched on:
   a layer without records here must never look like "nothing here". js/map.js holds the countries (REGIONS) and tells of a change. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.region) return;
  var note = document.getElementById('abroad-note'), from = document.getElementById('around-from');
  var ONLY_US = ['mvum', 'closures', 'wilderness', 'lots', 'hunting', 'burns', 'fires', 'mines', 'snow', 'gates', 'springs', 'plss', 'steep', 'snowdepth', 'radar', 'cell', 'airports', 'buildings'];
  var LIVE = ['steep', 'snowdepth', 'fires', 'hunting', 'burns', 'cell', 'snow'];     // off at first: switched on, they would be taken for an answer
  var WORDS = { CH: { topo: 'swisstopo', at: 'In Switzerland: ',
    fresh: 'Switzerland is new on this map. Not here yet: closed trails, ski runs, cantonal reserves and quiet zones, and saving map pictures for offline.', page: '/switzerland',
    notes: { trails: 'inside towns only signed trails are drawn. The classes are those of the signs. Red ones are steep, blue ones are for experienced mountaineers, and a gray path can be anything, also a climb: read the class before you go. Gray paths show when you zoom in. A signed trail that follows a road shows as a thin line inside the road, so keep Roads on too.', roads: 'roads and tracks. Small streets in towns are left to the base map. Whether you may drive one is not on record.',
      sites: 'from swisstopo. Opening times, fees and timetables are not on record: ask before you count on one. Zoom in for inns, stations and parking.', ski: 'from swisstopo. There are no ski runs here yet. Many lifts stand still between seasons and in bad weather: ask the operator.',
      land: 'federal wildlife reserves and parks. Cantonal and local reserves and wildlife quiet zones are missing.' },
    samples: { roadOther: 'Other road, street or track: status unknown', roadClosed: 'Road closed to vehicles',
      landOther: 'Federal wildlife reserve or park' },
    names: { land: 'Protected areas', sites: 'Huts, camping, lift stations and parking', ski: 'Lifts' },
    show: { sites: ['siteHut', 'siteCamp', 'siteLift', 'siteParking'], ski: ['lift'], roads: ['roadMain', 'roadOther', 'roadClosed'], trails: ['trailHiking', 'trailMountain', 'trailAlpine', 'trailFerrata', 'trailUnsigned'], land: ['landOther'] } } };
  // Is there anything of this part in the country on the map? js/layers.js counts only those.
  B.abroadHas = function (group, key) {
    var w = WORDS[B.region().id];
    return !w || ONLY_US.indexOf(group) < 0 && (!w.show[group] || w.show[group].indexOf(key) >= 0);
  };
  var were = [];
  function put(node, text) { were.push([node, node.textContent]); node.textContent = text; }
  function say() {
    var r = B.region(), on = r.id === 'US' ? [] : B.groups.filter(function (g) { return g.on && LIVE.indexOf(g.id) >= 0; }).map(function (g) { return g.label; });
    var text = on.length ? 'No data here for ' + r.name + ': ' + on.join(', ') + '.' : '';
    var far = r.id === 'CH' && B.map.getZoom() < 11 && B.groups.filter(function (g) { return g.on && (g.id === 'trails' || g.id === 'roads'); }).map(function (g) { return g.label.toLowerCase(); });      // DENSE in js/map.js
    if (far && far.length) text = 'Zoom in to see all ' + far.join(' and ') + '.' + (text ? ' ' + text : '');
    if (note.textContent !== text) note.textContent = text;
    note.hidden = !text;
  }
  var told = false;
  // A new country says so: once on the map, and always at the top of the layers.
  function fresh(w) {
    var list = document.getElementById('sec-' + B.groups[0].id), p, a;
    if (list) {
      p = document.createElement('p'); a = document.createElement('a');
      p.className = 'layer-note abroad-only abroad-new';
      p.textContent = w.fresh + ' ';
      a.href = w.page; a.textContent = 'What is missing';
      p.appendChild(a);
      list.parentNode.insertBefore(p, list);
      p = document.createElement('p');                 // every layer without data here by name, those that are on by default too
      p.className = 'layer-note abroad-only abroad-none';
      p.textContent = 'No data here for: ' + B.groups.filter(function (g) { return ONLY_US.indexOf(g.id) >= 0; }).map(function (g) { return g.label; }).join(', ') + '. An empty map says nothing about them.';
      list.parentNode.insertBefore(p, list);
    }
    if (!told) B.toast(w.fresh, true);
    told = true;
  }
  function look() {
    var r = B.region(), w = WORDS[r.id];
    document.documentElement.dataset.country = r.id;      // css/site.css: legend samples of one country only
    were.forEach(function (x) { x[0].textContent = x[1]; });
    were = [];
    Array.prototype.forEach.call(document.querySelectorAll('.abroad-only'), function (n) { n.remove(); });
    Array.prototype.forEach.call(document.querySelectorAll('.not-abroad'), function (n) { n.classList.remove('not-abroad'); });
    if (w) {
      put(from, w.topo);
      if (w.fresh) fresh(w);
      B.groups.forEach(function (g) {
        var sec = document.getElementById('sec-' + g.id), text = ONLY_US.indexOf(g.id) >= 0 ? 'no data here, this layer covers the United States only.' : w.notes[g.id];
        if (!sec || !text) return;
        Array.prototype.forEach.call(sec.querySelectorAll('.layer-note:not([role]):not(.layer-failed)'), function (n) { n.classList.add('not-abroad'); });      // about US agencies
        var p = document.createElement('p');
        p.className = 'layer-note abroad-only';
        p.textContent = w.at + text;
        sec.insertBefore(p, sec.children[1] || null);
        if (w.names[g.id]) for (var walk = document.createTreeWalker(sec, 4), t = walk.nextNode(); t; t = walk.nextNode()) if (t.textContent === g.label) put(t, w.names[g.id]);
        Array.prototype.forEach.call(sec.querySelectorAll('.samples li'), function (li) {
          var key = li.dataset.key, words = w.samples[key], span = words && li.querySelector('.abroad-word, span:not(.swatch):not(.swatch-icon):not([class])');
          if (w.show[g.id] && w.show[g.id].indexOf(key) < 0) li.classList.add('not-abroad');
          if (span) put(span, words);
        });
      });
    }
    say();
  }
  document.addEventListener('bcm:region', look);
  document.addEventListener('bcm:layers', say);
  B.map.on('zoomend', say);
  if (B.region().id !== 'US') look();
})();
