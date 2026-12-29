(function () {
  'use strict';
  var layers = window.BCM && window.BCM.layers;
  if (!layers || !layers.parts) return;
  var quick = document.querySelector('.quick-layers');
  var ids = ['radar', 'cell'], groups = [];
  quick.hidden = false;
  ids.forEach(function (id) {
    document.getElementById('quick-' + id).addEventListener('click', function () {
      layers.set(id, !layers.get(id));
    });
  });
  var help = document.querySelector('#panel .map-help');
  var folds = [];
  var trails = document.getElementById('sec-trails');
  trails.after(document.getElementById('sec-lots'), document.getElementById('sec-fires'), document.getElementById('sec-steep'));
  help.addEventListener('toggle', function () {
    folds.forEach(function (fold) { fold(help.open); });
  });
  document.querySelectorAll('#layer-list .layer').forEach(function (section) {
    var g = { id: section.id.slice(4), label: section.querySelector('.switch span').textContent };
    var sec = document.getElementById('sec-' + g.id);
    if (!sec) return;
    // Use the panel rows to avoid counting every visible feature on every toggle.
    var rows = sec.querySelectorAll('.samples li[data-key]:has(.switch)');
    var master = sec.querySelector('.switch'), label = master.querySelector('span');
    label.className = 'sr-only';
    var bar = document.createElement('div'), toggle = document.createElement('button'), tally = document.createElement('small');
    bar.className = 'layer-bar';
    toggle.type = 'button';
    toggle.textContent = g.label;
    toggle.append(tally);
    sec.prepend(bar);
    bar.append(toggle, master);
    function fold(open) {
      toggle.setAttribute('aria-expanded', String(open));
      sec.classList.toggle('folded', !open);
    }
    folds.push(fold);
    fold(false);
    toggle.addEventListener('click', function () { fold(sec.classList.contains('folded')); });
    if (!rows.length) return;
    var list = sec.querySelector('.samples');
    var head = document.createElement('div'), count = document.createElement('span'), all = document.createElement('button');
    head.className = 'part-summary';
    all.type = 'button';
    all.textContent = 'Show all';
    all.setAttribute('aria-label', 'Show all ' + g.label);
    all.addEventListener('click', function () {
      layers.all(g.id);
      if (!layers.get(g.id)) layers.set(g.id, true);
    });
    head.append(count, all);
    sec.insertBefore(head, list);
    rows.forEach(function (row) {
      var only = document.createElement('button');
      only.type = 'button';
      only.className = 'part-only';
      only.textContent = 'Only';
      only.setAttribute('aria-label', 'Show only ' + row.textContent);
      only.addEventListener('click', function () { layers.only(row.dataset.key); });
      row.appendChild(only);
    });
    groups.push(function () {
      var off = layers.hidden(g.id);
      var seasonal = g.id === 'mvum' && off && layers.parts(g.id).some(function (part) { return part.only; });
      var most = layers.size(g.id);          // another country has its own parts
      tally.classList.toggle('partial', !!off);
      var selected = most - off;
      var summary = seasonal ? !selected ? 'All switched off' : off === 1 ? 'Seasonal only' :
        'Seasonal · ' + selected + ' of ' + (most - 1) + ' classes' : selected + ' of ' + most;
      tally.textContent = most ? summary : '';
      count.textContent = seasonal ? summary : summary + ' selected';
      all.disabled = !off && layers.get(g.id);
    });
  });
  var woken = false;
  function sync() {
    ids.forEach(function (id) {
      document.getElementById('quick-' + id).setAttribute('aria-pressed', String(layers.get(id)));
    });
    document.getElementById('cell-source').hidden = !layers.get('cell');
    var badge = document.getElementById('quick-filter');
    var hidden = layers.hidden();
    if (!document.documentElement.classList.contains('embed-idle')) woken = true;
    if (!woken) {
      // Only the light sources are requested until the visitor uses the frame. Afterwards the rest stays on the map, also when the frame is left again.
      hidden = ['sites', 'ski'].reduce(function (n, id) { return n + (layers.get(id) ? layers.hidden(id) : 0); }, 0);
    }
    badge.hidden = !hidden;
    badge.textContent = hidden + ' hidden';
    badge.setAttribute('aria-label', hidden + ' layer filters active');
    var standing = document.getElementById('stand-hidden');        // the badge is out of sight while standing (js/stand.js)
    if (standing) { standing.hidden = !hidden; standing.textContent = hidden + (hidden === 1 ? ' kind' : ' kinds') + ' of lines or places switched off in Layers: hidden, not missing.'; }
    groups.forEach(function (update) { update(); });
  }
  document.addEventListener('bcm:layers', sync);
  if (window.BCM.embed) new MutationObserver(sync).observe(document.documentElement, { attributes: true, attributeFilter: ['class'] });
  sync();
})();

// Close a different menu before the selected button opens its own and sets focus.
(function () {
  'use strict';
  function switchMenu(event) {
    var button = event.target.closest('button');
    if (!button) return;
    ['find', 'panel', 'tools'].forEach(function (id) {
      if (button.getAttribute('aria-controls') !== id && !document.getElementById(id).hidden) {
        document.getElementById(id + '-close').click();
      }
    });
  }
  document.querySelector('.actions').addEventListener('click', switchMenu, true);
  document.getElementById('area-open').addEventListener('click', switchMenu, true);
})();
