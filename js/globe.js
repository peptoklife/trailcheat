/* Below the regional map's zoom limit, show Earth without requesting trail tiles
   for the whole world. Natural Earth 1:110m land, version 4.0.0, in lon/lat. */
(function () {
  'use strict';
  const B = window.BCM;
  if (!B || !B.map) return;
  const map = B.map, rad = Math.PI / 180;
  const out = document.querySelector('.maplibregl-ctrl-zoom-out');
  const dialog = document.createElement('dialog');
  dialog.id = 'earth';
  dialog.setAttribute('aria-label', 'Earth overview');
  const canvas = document.createElement('canvas');
  canvas.setAttribute('aria-label', 'Drag or use arrow keys to rotate Earth. The orange dot marks the map center.');
  const ctx = canvas.getContext('2d');
  if (!ctx || !out || !dialog.showModal) return;
  const controls = document.createElement('div');
  function button(text, name, action) {
    const b = document.createElement('button');
    b.type = 'button';
    b.textContent = text;
    b.setAttribute('aria-label', name);
    b.addEventListener('click', action);
    controls.appendChild(b);
    return b;
  }
  button('Back to map', 'Back to map', () => dialog.close());
  button('+', 'Zoom in', () => zoom(1));
  const less = button('−', 'Zoom out', () => zoom(-1));
  const credit = document.createElement('a');
  credit.textContent = 'Natural Earth';
  credit.href = 'https://www.naturalearthdata.com/downloads/110m-physical-vectors/';
  credit.target = '_blank';
  credit.rel = 'noopener';
  dialog.append(canvas, controls, credit);
  document.body.appendChild(dialog);

  let texture, center, origin, level, frame, drag, pinch;
  // Make a small equirectangular texture once. The globe samples it in the
  // direction of each visible point, so polygons never wrap across the horizon.
  function surface(rings) {
    const world = document.createElement('canvas');
    world.width = 2048;
    world.height = 1024;
    const g = world.getContext('2d');
    g.fillStyle = '#287693';
    g.fillRect(0, 0, world.width, world.height);
    g.fillStyle = '#b5cb91';
    g.strokeStyle = '#719b77';
    g.lineWidth = 1.4;
    g.beginPath();
    for (const ring of rings) {
      ring.forEach(([lon, lat], i) => {
        const x = (lon + 180) * world.width / 360, y = (90 - lat) * world.height / 180;
        if (i) g.lineTo(x, y); else g.moveTo(x, y);
      });
      g.closePath();
    }
    g.fill('evenodd');
    g.stroke();
    return g.getImageData(0, 0, world.width, world.height).data;
  }
  function radius() { return Math.min(canvas.clientWidth, canvas.clientHeight) * 0.43 * 1.65 ** level; }
  function draw() {
    frame = 0;
    if (!dialog.open || !texture) return;
    const w = canvas.clientWidth, h = canvas.clientHeight;
    const scale = Math.min(devicePixelRatio || 1, 1.5, 1100 / Math.max(w, h));
    const width = Math.round(w * scale), height = Math.round(h * scale);
    if (canvas.width !== width || canvas.height !== height) {
      canvas.width = width;
      canvas.height = height;
    }
    const image = ctx.createImageData(width, height), data = image.data;
    const r = radius() * scale, sin = Math.sin(center.lat), cos = Math.cos(center.lat);
    for (let j = 0; j < height; j++) {
      const y = (height / 2 - j) / r;
      for (let i = 0; i < width; i++) {
        const x = (i - width / 2) / r, z2 = 1 - x * x - y * y;
        if (z2 < 0) continue;
        const z = Math.sqrt(z2);
        const lon = center.lng + Math.atan2(x, z * cos - y * sin);
        const lat = Math.asin(Math.max(-1, Math.min(1, y * cos + z * sin)));
        const u = Math.floor((lon / (2 * Math.PI) + 1.5) * 2048) % 2048;
        const v = Math.min(1023, Math.floor((0.5 - lat / Math.PI) * 1024));
        const src = 4 * (v * 2048 + u), dst = 4 * (j * width + i);
        const light = 0.63 + 0.37 * z + 0.12 * (y - x);
        for (let k = 0; k < 3; k++) data[dst + k] = texture[src + k] * light + 38 * (1 - z) ** 3;
        data[dst + 3] = 255;
      }
    }
    ctx.putImageData(image, 0, 0);
    // Show the map's center only on the near side of the globe.
    const delta = origin.lng - center.lng;
    const a = Math.sin(origin.lat), b = Math.cos(origin.lat) * Math.cos(delta);
    if (a * sin + b * cos > 0) {
      const x = width / 2 + r * Math.cos(origin.lat) * Math.sin(delta);
      const y = height / 2 - r * (a * cos - b * sin);
      ctx.beginPath();
      ctx.arc(x, y, 6 * scale, 0, 2 * Math.PI);
      ctx.fillStyle = '#ed7236';
      ctx.fill();
      ctx.lineWidth = 2 * scale;
      ctx.strokeStyle = 'white';
      ctx.stroke();
    }
  }
  function repaint() { if (!frame) frame = requestAnimationFrame(draw); }
  function zoom(dir) {
    if (dir > 0 && level === 3) { dialog.close(); return; }
    level = Math.max(0, level + dir);
    less.disabled = level === 0;
    repaint();
  }
  function rotate(dx, dy) {
    center.lng -= dx / radius();
    center.lng = Math.atan2(Math.sin(center.lng), Math.cos(center.lng));
    center.lat = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, center.lat + dy / radius()));
    repaint();
  }
  function show() {
    if (dialog.open || B.busy || B.measuring || B.stand?.on() || document.documentElement.classList.contains('embed-idle')) return;
    const pt = map.getCenter();
    origin = { lng: pt.lng * rad, lat: pt.lat * rad };
    center = { ...origin };
    level = 3;
    less.disabled = false;
    dialog.showModal();
    if (texture) repaint();
    else fetch('assets/globe-land.json').then(r => {
      if (!r.ok) throw new Error('Earth overview unavailable');
      return r.json();
    }).then(rings => {
      texture = surface(rings);
      repaint();
    }).catch(() => {
      dialog.close();
      B.toast('The Earth overview did not load. Check your signal and try again.', true);
    });
  }
  const atLimit = () => map.getZoom() <= map.getMinZoom() + 0.01;
  // MapLibre disables its minus button at the minimum. Keep it available
  // there for the next step out, without changing the trail map's bounds.
  function more() {
    if (atLimit() && !B.stand?.on()) {
      out.disabled = false;
      out.setAttribute('aria-disabled', 'false');
    }
  }
  map.on('zoomend', more);
  map.on('moveend', more);
  out.addEventListener('click', e => {
    if (!atLimit()) return;
    e.stopImmediatePropagation();
    show();
  }, true);
  const root = map.getContainer();
  root.addEventListener('wheel', e => {
    if (e.deltaY <= 0 || !atLimit() || !e.target.closest('.maplibregl-canvas')) return;
    e.preventDefault();
    e.stopPropagation();
    show();
  }, { capture: true, passive: false });
  root.addEventListener('keydown', e => {
    if (e.key === '-' && atLimit()) { e.preventDefault(); e.stopPropagation(); show(); }
  }, true);
  const distance = touches => Math.hypot(touches[0].clientX - touches[1].clientX, touches[0].clientY - touches[1].clientY);
  root.addEventListener('touchstart', e => { if (e.touches.length === 2) pinch = distance(e.touches); }, { passive: true });
  root.addEventListener('touchmove', e => {
    if (e.touches.length === 2 && atLimit() && distance(e.touches) < pinch - 20) {
      e.preventDefault();
      show();
    }
  }, { passive: false });
  root.addEventListener('touchend', () => { pinch = 0; });
  let wheel = 0;
  dialog.addEventListener('wheel', e => {
    e.preventDefault();
    wheel += e.deltaY;
    if (Math.abs(wheel) >= 40 || e.deltaMode) { zoom(wheel > 0 ? -1 : 1); wheel = 0; }
  }, { passive: false });
  dialog.addEventListener('keydown', e => {
    const moves = { ArrowLeft: [-40, 0], ArrowRight: [40, 0], ArrowUp: [0, -40], ArrowDown: [0, 40] };
    if (moves[e.key]) { e.preventDefault(); rotate(...moves[e.key]); }
    if (e.key === '+' || e.key === '=') zoom(1);
    if (e.key === '-') zoom(-1);
  });
  canvas.addEventListener('pointerdown', e => {
    if (!e.isPrimary) return;
    drag = e;
    canvas.setPointerCapture(e.pointerId);
  });
  canvas.addEventListener('pointermove', e => {
    if (!drag || !e.isPrimary || pinch) return;
    rotate(e.clientX - drag.clientX, e.clientY - drag.clientY);
    drag = e;
  });
  canvas.addEventListener('lostpointercapture', () => { drag = null; });
  canvas.addEventListener('touchstart', e => { if (e.touches.length === 2) pinch = distance(e.touches); });
  canvas.addEventListener('touchmove', e => {
    if (e.touches.length !== 2 || !pinch) return;
    const d = distance(e.touches);
    if (Math.abs(d - pinch) > 30) { zoom(d > pinch ? 1 : -1); pinch = d; }
  });
  canvas.addEventListener('touchend', () => { pinch = 0; drag = null; });
  dialog.addEventListener('close', () => { drag = null; pinch = wheel = 0; });
  window.addEventListener('resize', repaint);
})();
