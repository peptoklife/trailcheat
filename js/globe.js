/* Below the regional map's zoom limit, show a flat overview and then Earth without requesting trail tiles
   for the whole world. Natural Earth 1:110m land, version 4.0.0, in lon/lat. */
(function () {
  'use strict';
  const B = window.BCM;
  if (!B || !B.map) return;
  const map = B.map, rad = Math.PI / 180;
  const out = document.querySelector('.maplibregl-ctrl-zoom-out');
  const dialog = document.createElement('dialog');
  dialog.id = 'earth';
  dialog.setAttribute('aria-label', 'Map overview');
  const canvas = document.createElement('canvas');
  // Natural Earth 1:50m Admin 1, US states, v5.1.1. Simplified as a shared coverage.
  const flat = document.createElement('canvas');
  flat.setAttribute('aria-hidden', 'true');
  flat.style.position = 'absolute';
  flat.style.inset = '0';
  flat.style.pointerEvents = 'none';
  const plane = flat.getContext('2d');
  const ctx = canvas.getContext('2d');
  if (!plane || !ctx || !out || !dialog.showModal) return;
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
  const moreIn = button('+', 'Zoom in', () => zoom(1));
  const less = button('−', 'Zoom out', () => zoom(-1));
  const credit = document.createElement('a');
  credit.textContent = 'Natural Earth';
  credit.href = 'https://www.naturalearthdata.com/downloads/';
  credit.target = '_blank';
  credit.rel = 'noopener';
  dialog.append(flat, canvas, controls, credit);
  document.body.appendChild(dialog);

  // Each step spans this many degrees along the shorter screen edge.
  // The 72° stop fits the contiguous US even on a portrait phone.
  const spans = [180, 116, 72, 36, 18, 9, 4.5];
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  let coast, texture, states, center, origin, level, frame, drag, pinch, moved, transition;
  const onGlobe = () => level === -1;
  // Make a small equirectangular texture once. The globe samples it in the
  // direction of each visible point, so polygons never wrap across the horizon.
  function surface(rings) {
    const world = document.createElement('canvas');
    coast = new Path2D();
    world.width = 2048;
    world.height = 1024;
    const g = world.getContext('2d');
    g.fillStyle = '#287693';
    g.fillRect(0, 0, world.width, world.height);
    g.fillStyle = '#b5cb91';
    g.strokeStyle = '#719b77';
    g.lineWidth = 1.4;
    for (const ring of rings) {
      ring.forEach(([lon, lat], i) => {
        const x = (lon + 180) * world.width / 360, y = (90 - lat) * world.height / 180;
        if (i) coast.lineTo(x, y); else coast.moveTo(x, y);
      });
      coast.closePath();
    }
    g.fill(coast, 'evenodd');
    g.stroke(coast);
    return g.getImageData(0, 0, world.width, world.height).data;
  }
  function radius() { return Math.min(canvas.clientWidth, canvas.clientHeight) * 0.43; }
  function scaleFor(span) { return Math.min(canvas.clientWidth, canvas.clientHeight) / (span * rad); }
  function dot(g, x, y, scale) {
    g.beginPath();
    g.arc(x, y, 6 * scale, 0, 2 * Math.PI);
    g.fillStyle = '#ed7236';
    g.fill();
    g.lineWidth = 2 * scale;
    g.strokeStyle = 'white';
    g.stroke();
  }
  function drawFlat(width, height, scale) {
    const pixels = scaleFor(spans[level]) * scale;
    const period = 2 * Math.PI * pixels;
    const left = width / 2 - (Math.PI + center.lng) * pixels;
    const top = height / 2 - (Math.PI / 2 - center.lat) * pixels;
    if (flat.width !== width || flat.height !== height) {
      flat.width = width;
      flat.height = height;
    }
    plane.fillStyle = '#287693';
    plane.fillRect(0, 0, width, height);
    for (let x = left - Math.ceil(left / period) * period; x < width; x += period) {
      plane.save();
      plane.translate(x, top);
      plane.scale(period / 2048, period / 2048);
      plane.fillStyle = '#b5cb91';
      plane.strokeStyle = '#719b77';
      plane.lineWidth = 1.1 * scale * 2048 / period;
      plane.fill(coast, 'evenodd');
      plane.stroke(coast);
      plane.restore();
    }
    const x = lon => width / 2 + Math.atan2(Math.sin(lon - center.lng), Math.cos(lon - center.lng)) * pixels;
    const y = lat => height / 2 + (center.lat - lat) * pixels;
    if (states && spans[level] <= 116) {
      const labels = [];
      plane.textAlign = 'center';
      plane.textBaseline = 'middle';
      plane.font = '600 ' + Math.min(15, 10 + 90 / spans[level]) * scale + 'px system-ui';
      plane.fillStyle = '#234f3e';
      plane.strokeStyle = '#6c946d';
      plane.lineWidth = 0.9 * scale;
      for (const [code, lon, lat, rings] of states) {
        plane.beginPath();
        for (const ring of rings) {
          const offset = x(ring[0][0] * rad) - ring[0][0] * rad * pixels;
          ring.forEach(([lng, latitude], i) => {
            const px = offset + lng * rad * pixels, py = y(latitude * rad);
            if (i) plane.lineTo(px, py); else plane.moveTo(px, py);
          });
          plane.closePath();
        }
        plane.save();
        plane.fillStyle = '#c8d8a2';
        plane.fill();
        plane.stroke();
        plane.restore();
        const px = x(lon * rad), py = y(lat * rad);
        if (spans[level] === 116 && code !== 'AK' && code !== 'HI') continue;
        if (Math.hypot(px - x(origin.lng), py - y(origin.lat)) < 20 * scale ||
            labels.some(([a, b]) => Math.abs(a - px) < 23 * scale && Math.abs(b - py) < 14 * scale)) continue;
        labels.push([px, py]);
        plane.fillText(code, px, py);
      }
    }
    if (spans[level] >= 36) {
      plane.font = '600 ' + 14 * scale + 'px Georgia, serif';
      plane.textAlign = 'center';
      plane.fillStyle = '#163f35';
      plane.textBaseline = 'middle';
      for (const [name, lon, lat] of [['United States', -96, 38], ['Canada', -105, 57], ['Mexico', -102, 23]]) {
        if (name === 'United States' && states && spans[level] < 116) continue;
        const px = x(lon * rad), py = y(lat * rad);
        if (Math.hypot(px - x(origin.lng), py - y(origin.lat)) > 50 * scale) {
          plane.lineWidth = 3 * scale;
          plane.strokeStyle = '#d0dfa9';
          plane.strokeText(name, px, py);
          plane.fillText(name, px, py);
        }
      }
    }
    if (spans[level] <= 18) {
      const box = map.getBounds();
      const w = (box.getEast() - box.getWest()) * rad * pixels;
      const h = (box.getNorth() - box.getSouth()) * rad * pixels;
      plane.strokeStyle = '#214c40';
      plane.lineWidth = 1.5 * scale;
      plane.strokeRect(x(origin.lng) - w / 2, y(origin.lat) - h / 2, w, h);
    }
    dot(plane, x(origin.lng), y(origin.lat), scale);
  }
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
    if (!onGlobe()) {
      drawFlat(width, height, scale);
      return;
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
      dot(ctx, x, y, scale);
    }
  }
  function repaint() { if (!frame) frame = requestAnimationFrame(draw); }
  function setView(next) {
    const wasGlobe = onGlobe();
    const previous = spans[level], oldCenter = center;
    level = next;
    if (onGlobe() && document.activeElement === less) moreIn.focus({ preventScroll: true });
    less.disabled = onGlobe();
    if (!moved && origin.lng / rad >= -126 && origin.lng / rad <= -66 &&
        origin.lat / rad >= 24 && origin.lat / rad <= 50) {
      // Keep the selected spot marked while widening toward the country.
      const amount = onGlobe() ? 1 : Math.min(1, Math.max(0, (spans[level] - 18) / 54));
      // The next stop west of the mainland includes Hawaii and the Aleutians.
      const west = spans[level] === 116;
      center = { lng: origin.lng + ((west ? -122 : -96) * rad - origin.lng) * amount,
                 lat: origin.lat + ((west ? 44 : 38) * rad - origin.lat) * amount };
    }
    const view = onGlobe() ? 'Earth overview' : 'Flat map overview';
    dialog.setAttribute('aria-label', view);
    canvas.setAttribute('aria-label', 'Drag or use arrow keys to ' + (onGlobe() ? 'rotate Earth' : 'pan the map') +
      '. The orange dot marks the map center.');
    if (transition) transition.cancel();
    canvas.style.opacity = onGlobe() ? '1' : '0';
    flat.style.opacity = onGlobe() ? '0' : '1';
    if (texture && wasGlobe !== onGlobe() && !reduced.matches) {
      // Keep the last frame visible as the other projection fades in.
      const leaving = onGlobe() ? flat : canvas;
      transition = leaving.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, easing: 'ease-in-out' });
    } else if (dialog.open && !onGlobe() && previous && !reduced.matches) {
      const ratio = spans[level] / previous;
      const dx = (center.lng - oldCenter.lng) * scaleFor(previous);
      const dy = (oldCenter.lat - center.lat) * scaleFor(previous);
      transition = flat.animate([
        { transform: 'translate(' + dx + 'px, ' + dy + 'px) scale(' + ratio + ')' },
        { transform: 'none' }
      ], { duration: 210, easing: 'ease-out' });
    }
    repaint();
  }
  function zoom(dir) {
    if (dir > 0 && level === spans.length - 1) { dialog.close(); return; }
    const next = Math.max(-1, level + dir);
    if (next !== level) setView(next);
  }
  function rotate(dx, dy) {
    moved = true;
    if (transition) transition.cancel();
    const size = onGlobe() ? radius() : scaleFor(spans[level]);
    center.lng -= dx / size;
    center.lng = Math.atan2(Math.sin(center.lng), Math.cos(center.lng));
    center.lat = Math.max(-Math.PI / 2, Math.min(Math.PI / 2, center.lat + dy / size));
    repaint();
  }
  function show() {
    if (dialog.open || B.busy || B.measuring || B.stand?.on() || document.documentElement.classList.contains('embed-idle')) return;
    const pt = map.getCenter();
    origin = { lng: pt.lng * rad, lat: pt.lat * rad };
    center = { ...origin };
    moved = false;
    level = spans.length - 1;
    setView(level);
    dialog.showModal();
    if (!states) fetch('assets/overview-states.json').then(r => r.ok ? r.json() : null).then(data => {
      if (Array.isArray(data)) { states = data; repaint(); }
    }).catch(() => {}); // Older offline copies still have the coastline.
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
    if (e.touches.length === 2 && pinch && atLimit() && distance(e.touches) < pinch - 20) {
      e.preventDefault();
      show();
    }
  }, { passive: false });
  root.addEventListener('touchend', () => { pinch = 0; });
  let wheel = 0, lastWheel = 0;
  dialog.addEventListener('wheel', e => {
    e.preventDefault();
    if (!e.deltaY) return;
    if (e.timeStamp - lastWheel > 200 || Math.sign(wheel) !== Math.sign(e.deltaY)) wheel = 0;
    wheel += e.deltaY;
    if (Math.abs(wheel) >= 40 || e.deltaMode) {
      zoom(wheel > 0 ? -1 : 1);
      wheel = 0;
    }
    lastWheel = e.timeStamp;
  }, { passive: false });
  dialog.addEventListener('keydown', e => {
    const moves = { ArrowLeft: [-40, 0], ArrowRight: [40, 0], ArrowUp: [0, -40], ArrowDown: [0, 40] };
    if (moves[e.key]) { e.preventDefault(); rotate(...moves[e.key]); }
    if (e.key === '+' || e.key === '=' || e.key === '-') { e.preventDefault(); zoom(e.key === '-' ? -1 : 1); }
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
  dialog.addEventListener('close', () => {
    drag = null;
    pinch = wheel = 0;
    if (transition) transition.cancel();
    flat.width = canvas.width = 0;
    flat.height = canvas.height = 0;
  });
  window.addEventListener('resize', repaint);
})();
