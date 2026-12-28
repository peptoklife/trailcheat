/* Arrange existing map controls without replacing their event handlers. */
(function () {
  'use strict';
  let $ = (q) => document.querySelector(q),
    node = (tag, id, par) => {
      let e = document.createElement(tag);
      e.id = id;
      par.append(e);
      return e;
    };
  let f = node('nav', 'fresh', document.body),
    first = node('div', 'first', f),
    second = node('div', 'second', f),
    base = node('div', 'base', document.body);
  first.append($('.home-link'), $('#find-open'), $('.bar-link'));
  $('.home-link').replaceChildren($('.compact-mark'), 'Home');
  $('#find-open span').remove();
  $('#find-open').prepend('Search trails, places or GPS');
  $('.bar-link').setAttribute('aria-label', 'Downloads');
  second.append($('#panel-open'), $('#tools-open'), $('#locate'));
  base.append($('.seg'));
  document.body.prepend(f);
  $('#find-box').placeholder = 'Search trails, places or GPS';
  let panel = $('#panel .panel-body'),
    tools = $('#tools .tools-body');
  function title(par, str) {
    let h = document.createElement('h3');
    h.textContent = str;
    par.append(h);
  }
  function add(par, ids) {
    for (let id of ids.split(' ')) {
      let e = $('#' + id);
      if (e) {
        e.classList.add('fresh-row');
        par.append(e);
      }
    }
  }
  let root = document.createElement('div');
  panel.prepend(root);
  title(root, 'Choose an activity');
  let pp = node('div', 'pick', root);
  pp.className = 'fresh-presets';
  for (let id of ['rider', 'hiker', 'hunter', 'winter'])
    pp.append($('#preset-' + id));
  title(root, 'Quick layers');
  $('#top-bars').prepend($('#quick-filter'));
  root.append($('.quick-layers'));
  for (let e of $('.quick-layers').children) e.classList.add('fresh-row');
  $('#quick-cell').lastChild.textContent = 'Cell coverage';
  $('#quick-radar').lastChild.textContent = 'Weather radar';
  title(root, 'Map details');
  let t = document.createElement('div');
  tools.prepend(t);
  title(t, 'Before you go');
  add(t, 'tool-known tool-plan tool-offline tool-weather');
  title(t, 'On the trail');
  add(t, 'tool-track tool-truck tool-back tool-measure tool-share tool-ride');
  title(t, 'More tools');
  add(t, 'tool-me tool-sun tool-radar');

  for (let h of [...tools.querySelectorAll(':scope > h3')]) {
    if (
      ['Field tools', 'Offline', 'Layer presets', 'Track and measure'].includes(
        h.textContent,
      )
    )
      h.remove();
  }
  tools.querySelectorAll('.tool-row').forEach((row) => {
    if (!row.children.length && !row.textContent.trim()) row.remove();
  });
  let all = $('#preset-all');
  all.classList.add('fresh-row');
  all.textContent = 'Turn on all activity layers';
  pp.after(all);

  f.setAttribute('aria-label', 'Map controls');
  for (let button of [
    ...pp.children,
    all,
  ]) {
    button.addEventListener('click', () => $('#panel-close').click());
  }
  f.addEventListener(
    'click',
    (event) => {
      let button = event.target.closest('button');
      if (!button) return;
      for (let id of ['find', 'panel', 'tools'])
        if (button.getAttribute('aria-controls') !== id && !$('#' + id).hidden)
          $('#' + id + '-close').click();
    },
    true,
  );

  window.BCM?.map?.resize();
})();
if (document.documentElement.classList.contains('embed')) {
  const root = document.documentElement,
    seg = document.querySelector('.seg');
  const refresh = () => {
    const dest = document.querySelector(
      root.classList.contains('embed-idle') ? '.bar' : '#base',
    );
    if (seg.parentElement !== dest) dest.append(seg);
    requestAnimationFrame(() => window.BCM?.map?.resize());
  };
  new MutationObserver(refresh).observe(root, {
    attributes: true,
    attributeFilter: ['class'],
  });
  refresh();
}
(() => {
  const root = document.documentElement,
    nav = document.querySelector('#fresh');
  const back = document.createElement('button');
  back.id = 'back-map';
  back.innerHTML =
    '<svg width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" aria-hidden="true"><path d="M20 12H4m7-7-7 7 7 7"/></svg>Back to map';
  document.body.append(back);
  const exit = () => document.querySelector('#stand-switch').click();
  back.onclick = exit;
  let parentButton = null;
  if (window.parent !== window && root.classList.contains('embed')) {
    try {
      parentButton = parent.document.querySelector('#mapwin-size');
    } catch {
      /* No access to an external frame. */
    }
  }
  let standing = false;
  function layout() {
    const entering = root.classList.contains('standing');
    if (entering && !standing) {
      // Wide screens start with credits open, which covers the round map.
      document.querySelector('.maplibregl-compact-show .maplibregl-ctrl-attrib-button')?.click();
    }
    standing = entering;
    if (parentButton)
      parentButton.style.display = root.classList.contains('standing')
        ? 'none'
        : '';
    root.style.setProperty('--end', nav.getBoundingClientRect().bottom + 'px');
  }
  const credits = document.querySelector('.maplibregl-ctrl-attrib');
  if (credits) new ResizeObserver(() => {
    root.style.setProperty('--credit-space', Math.ceil(credits.getBoundingClientRect().height) + 20 + 'px');
  }).observe(credits);
  // The expanded credits can leave just a sliver of a phone card visible.
  // Fold them on opening a card. The information button remains available.
  if (credits) {
    const cards = '#plan-bar, .offline-card';
    const foldCredits = (card) => {
      if (!card.hidden && credits.classList.contains('maplibregl-compact-show'))
        credits.querySelector('.maplibregl-ctrl-attrib-button')?.click();
    };
    new MutationObserver((changes) => {
      changes.forEach(({ target }) => { if (target.matches(cards)) foldCredits(target); });
    }).observe(document.body, { attributes: true, attributeFilter: ['hidden'], subtree: true });
    document.querySelectorAll(cards).forEach(foldCredits);
  }
  const bars = document.getElementById('top-bars');
  if (bars) new ResizeObserver(() => {
    root.style.setProperty('--bars-bottom', Math.ceil(bars.getBoundingClientRect().bottom) + 'px');
  }).observe(bars);
  new ResizeObserver(layout).observe(nav);
  new MutationObserver(layout).observe(root, {
    attributes: true,
    attributeFilter: ['class'],
  });
  window.addEventListener('resize', layout);
  document.addEventListener(
    'keydown',
    (e) => {
      if (e.key === 'Escape' && root.classList.contains('standing')) {
        e.stopImmediatePropagation();
        exit();
      }
    },
    true,
  );
  layout();
})();
(() => {
  const row = document.querySelector('#plan-vehicle'),
    grid = document.createElement('div');
  grid.id = 'trip-activities';
  grid.setAttribute('role', 'group');
  grid.setAttribute('aria-label', 'Travel mode');
  row.removeAttribute('aria-label');
  document.querySelector('#plan-help').before(grid);
  for (const [mode, label] of Object.entries({
    foot: 'Hiking',
    bicycle: 'Cycling',
    car: 'Driving',
    motorcycle: 'Dirt bike',
    atv: 'ATV',
    utv: 'UTV',
  })) {
    const target = document.querySelector(
      '#plan-kind [data-plan="' + mode + '"]',
    );
    const button = document.createElement('button');
    button.type = 'button';
    button.dataset.travel = mode;
    button.dataset.icon = target.dataset.icon;
    button.textContent = label;
    if (['atv', 'utv'].includes(mode)) {
      const detail = document.createElement('small');
      detail.textContent = mode === 'atv' ? '50 in or less' : 'Over 50 in';
      button.append(detail);
    }
    button.onclick = () => {
      target.click();
      button.focus({ preventScroll: true });
      document.querySelector('#plan-bar').scrollTop = 0;
    };
    grid.append(button);
  }
  const prompt = document.createElement('p');
  prompt.id = 'trip-prompt';
  prompt.textContent = 'How are you traveling?';
  grid.before(prompt);
  function syncMode() {
    prompt.hidden = !row.hasAttribute('data-choose');
    for (const b of grid.children)
      b.setAttribute(
        'aria-pressed',
        String(!row.hasAttribute('data-choose') && b.dataset.icon === row.dataset.icon),
      );
  }
  new MutationObserver(syncMode).observe(row, {
    attributes: true,
    attributeFilter: ['data-icon', 'data-choose'],
  });
  syncMode();
})();
(() => {
  const $ = (id) => document.getElementById(id);
  function shorten(button, label) {
    const full = button.textContent.trim();
    button.setAttribute('aria-label', label);
    button.title = full;
    for (const n of [...button.childNodes]) if (n.nodeType === 3) n.remove();
    button.append(label);
  }
  const places = document.createElement('div');
  places.className = 'compact-actions';
  $('plan-add-tap').before(places);
  for (const [id, label] of Object.entries({
    tap: 'Tap map',
    search: 'Search',
    me: 'My location',
    marks: 'Markers',
  })) {
    const b = $('plan-add-' + id);
    shorten(b, label);
    places.append(b);
  }
  const help = $('plan-help');
  new MutationObserver(() => {
    const label = help.textContent.startsWith('Pick a start')
      ? 'Start from'
      : help.textContent.startsWith('Now add')
        ? 'Next stop'
        : '';
    if (label) help.textContent = label;
  }).observe(help, { childList: true });
  const date = $('plan-vehicle');
  function labelDate() {
    date.setAttribute('aria-label', 'Trip date ' + date.lastElementChild.textContent + ', change date or activity');
  }
  new MutationObserver(labelDate).observe(date.lastElementChild, {childList: true});
  labelDate();
  const tools = $('tool-plan').parentElement;
  for (const heading of [...tools.querySelectorAll('h3')]) {
    const block = document.createElement('div');
    block.className = 'compact-actions';
    while (heading.nextElementSibling?.matches('button'))
      block.append(heading.nextElementSibling);
    heading.after(block);
  }
  for (const [id, label] of Object.entries({
    plan: 'Plan a trip',
    offline: 'Save offline',
    ride: 'Vehicle rules',
    weather: 'Weather',
    track: 'Record track',
    truck: 'Mark camp or car',
    back: 'Way back',
    measure: 'Measure',
    share: 'Share location',
    me: 'My icon',
    sun: 'Sun & shade',
    radar: 'Radar in Layers',
  })) {
    const b = $('tool-' + id);
    if (b) shorten(b, label);
  }
})();
