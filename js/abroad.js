/* Trailcheat: outside the United States. Most layers and live services on this map are American. In another country the panel says so
   beside each of them, the legend uses that country's words, and a note on the map names every such layer that is switched on:
   a layer without records here must never look like "nothing here". js/map.js holds the countries (REGIONS) and tells of a change. */
(function () {
  'use strict';
  var B = window.BCM;
  if (!B || !B.region) return;
  var note = document.getElementById('abroad-note'), from = document.getElementById('around-from');
  var ONLY_US = ['mvum', 'wilderness', 'lots', 'sites', 'hunting', 'burns', 'fires', 'mines', 'snow', 'ski', 'gates', 'springs', 'plss', 'steep', 'snowdepth', 'radar', 'cell'];
  var LIVE = ['steep', 'snowdepth', 'fires', 'hunting', 'burns', 'cell', 'snow'];     // off at first: switched on, they would be taken for an answer
  var WORDS = { CH: { topo: 'swisstopo', at: 'In Switzerland: ',
    notes: { trails: 'signed hiking trails and other paths. Tap one for its class: some are only for experienced mountaineers.', roads: 'roads and tracks. Whether you may drive one is not on record.',
      land: 'federal wildlife reserves and parks. Cantonal and local reserves and wildlife quiet zones are missing.' },
    samples: { trailOther: 'Hiking trail or path: tap for its class', roadOther: 'Other road, street or track: status unknown', roadClosed: 'Road closed to vehicles',
      landOther: 'Federal wildlife reserve or park' },
    names: { land: 'Protected areas' },
    show: { roads: ['roadMain', 'roadOther', 'roadClosed'], trails: ['trailOther'], land: ['landOther'] } } };
  var were = [];
  function put(node, text) { were.push([node, node.textContent]); node.textContent = text; }
  function say() {
    var r = B.region(), on = r.id === 'US' ? [] : B.groups.filter(function (g) { return g.on && LIVE.indexOf(g.id) >= 0; }).map(function (g) { return g.label; });
    var text = on.length ? 'No data here for ' + r.name + ': ' + on.join(', ') + '.' : '';
    if (note.textContent !== text) note.textContent = text;
    note.hidden = !on.length;
  }
  function look() {
    var r = B.region(), w = WORDS[r.id];
    were.forEach(function (x) { x[0].textContent = x[1]; });
    were = [];
    Array.prototype.forEach.call(document.querySelectorAll('.abroad-only'), function (n) { n.remove(); });
    Array.prototype.forEach.call(document.querySelectorAll('.not-abroad'), function (n) { n.classList.remove('not-abroad'); });
    if (w) {
      put(from, w.topo);
      B.groups.forEach(function (g) {
        var sec = document.getElementById('sec-' + g.id), text = ONLY_US.indexOf(g.id) >= 0 ? 'no data yet, this layer covers the United States only.' : w.notes[g.id];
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
  if (B.region().id !== 'US') look();
})();
