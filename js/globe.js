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
  // A message of the map's own would lie hidden under this window
  const note = document.createElement('p');
  note.setAttribute('role', 'status');
  note.hidden = true;
  dialog.append(flat, canvas, controls, credit, note);
  document.body.appendChild(dialog);

  // The flat overview is drawn in the trail map's own projection and at its zoom, so the one goes on where the other ends.
  // center and origin are { x: longitude, y: height on that projection }, in radians. z is the trail map's zoom number.
  // The + and - buttons stop where the shorter screen edge spans this many degrees; 72 fits the contiguous US on a portrait phone.
  const stops = [4.5, 9, 18, 36, 72, 116, 180];
  const reduced = window.matchMedia('(prefers-reduced-motion: reduce)');
  let coast, texture, states, shapes, center, origin, z, aim, pin, globe, frame = 0, last = 0, drag, pinch, moved, transition, leaving, handed, been, dragged, quiet, past = 0;
  const onGlobe = () => globe;
  const up = lat => Math.log(Math.tan(Math.PI / 4 + Math.max(-85, Math.min(85, lat)) * rad / 2));      // latitude in degrees to height
  const latOf = y => 2 * Math.atan(Math.exp(y)) - Math.PI / 2;                                         // and back, in radians
  const wrap = a => Math.atan2(Math.sin(a), Math.cos(a));
  const short = () => Math.min(canvas.clientWidth, canvas.clientHeight);
  const size = at => 512 * 2 ** at / (2 * Math.PI);                                                    // pixels in one radian
  const spanAt = at => short() / size(at) / rad;
  const zoomFor = span => Math.log2(short() * 360 / span / 512);
  const nearest = () => map.getMinZoom();             // here the trail map takes over
  const farthest = () => zoomFor(180);                // past this comes the globe
  function outline(rings) {
    const path = new Path2D();
    for (const ring of rings) {
      ring.forEach(([lon, lat], i) => path[i ? 'lineTo' : 'moveTo'](lon * rad, -up(lat)));
      path.closePath();
    }
    return path;
  }
  // Make a small equirectangular texture once. The globe samples it in the
  // direction of each visible point, so polygons never wrap across the horizon.
  function surface(rings) {
    const world = document.createElement('canvas');
    const land = new Path2D();
    coast = outline(rings);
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
        if (i) land.lineTo(x, y); else land.moveTo(x, y);
      });
      land.closePath();
    }
    g.fill(land, 'evenodd');
    g.stroke(land);
    return g.getImageData(0, 0, world.width, world.height).data;
  }
  function radius() { return short() * 0.43; }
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
    const pixels = size(z) * scale, span = spanAt(z), period = 2 * Math.PI;
    const half = width / 2 / pixels;
    if (flat.width !== width || flat.height !== height) {
      flat.width = width;
      flat.height = height;
    }
    plane.fillStyle = '#287693';
    plane.fillRect(0, 0, width, height);
    // Once for each copy of the world in sight: the Aleutians and a wide screen reach over the date line.
    const copies = [];
    for (let k = Math.ceil((center.x - half - Math.PI) / period); k * period - Math.PI <= center.x + half; k++) copies.push(k * period);
    function paint(path, line, wide, fill, rule) {
      for (const shift of copies) {
        plane.setTransform(pixels, 0, 0, pixels, width / 2 + (shift - center.x) * pixels, height / 2 + center.y * pixels);
        plane.fillStyle = fill;
        plane.strokeStyle = line;
        plane.lineWidth = wide * scale / pixels;
        plane.lineJoin = 'round';
        plane.fill(path, rule);
        plane.stroke(path);
      }
      plane.setTransform(1, 0, 0, 1, 0, 0);
    }
    paint(coast, '#719b77', 1.1, '#b5cb91', 'evenodd');
    const x = lon => width / 2 + wrap(lon - center.x) * pixels;
    const y = high => height / 2 + (center.y - high) * pixels;
    if (states && span <= 130) {
      if (!shapes) shapes = states.map(s => outline(s[3]));
      for (const shape of shapes) paint(shape, '#6c946d', 0.9, '#c8d8a2', 'nonzero');
      const labels = [];
      plane.textAlign = 'center';
      plane.textBaseline = 'middle';
      plane.font = '600 ' + Math.min(15, 10 + 90 / span) * scale + 'px system-ui';
      plane.fillStyle = '#234f3e';
      for (const [code, lon, lat] of states) {
        const px = x(lon * rad), py = y(up(lat));
        if (span > 94 && code !== 'AK' && code !== 'HI') continue;
        if (Math.hypot(px - x(origin.x), py - y(origin.y)) < 20 * scale ||
            labels.some(([a, b]) => Math.abs(a - px) < 23 * scale && Math.abs(b - py) < 14 * scale)) continue;
        labels.push([px, py]);
        plane.fillText(code, px, py);
      }
    }
    if (span >= 36) {
      plane.font = '600 ' + 14 * scale + 'px Georgia, serif';
      plane.textAlign = 'center';
      plane.fillStyle = '#163f35';
      plane.textBaseline = 'middle';
      for (const [name, lon, lat] of [['United States', -96, 38], ['Canada', -105, 57], ['Mexico', -102, 23]]) {
        if (name === 'United States' && states && span <= 94) continue;
        const px = x(lon * rad), py = y(up(lat));
        if (Math.hypot(px - x(origin.x), py - y(origin.y)) > 50 * scale) {
          plane.lineWidth = 3 * scale;
          plane.strokeStyle = '#d0dfa9';
          plane.strokeText(name, px, py);
          plane.fillText(name, px, py);
        }
      }
    }
    if (span <= 18) {
      const box = map.getBounds(), a = x(box.getWest() * rad), b = y(up(box.getNorth()));
      plane.strokeStyle = '#214c40';
      plane.lineWidth = 1.5 * scale;
      plane.strokeRect(a, b, x(box.getEast() * rad) - a, y(up(box.getSouth())) - b);
    }
    dot(plane, x(origin.x), y(origin.y), scale);
  }
  function draw(now) {
    frame = 0;
    if (!dialog.open || leaving) return;
    if (!onGlobe() && step(now)) return;
    if (!texture) return;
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
    const here = latOf(center.y), there = latOf(origin.y);
    const r = radius() * scale, sin = Math.sin(here), cos = Math.cos(here);
    for (let j = 0; j < height; j++) {
      const y = (height / 2 - j) / r;
      for (let i = 0; i < width; i++) {
        const x = (i - width / 2) / r, z2 = 1 - x * x - y * y;
        if (z2 < 0) continue;
        const depth = Math.sqrt(z2);
        const lon = center.x + Math.atan2(x, depth * cos - y * sin);
        const lat = Math.asin(Math.max(-1, Math.min(1, y * cos + depth * sin)));
        const u = Math.floor((lon / (2 * Math.PI) + 1.5) * 2048) % 2048;
        const v = Math.min(1023, Math.floor((0.5 - lat / Math.PI) * 1024));
        const src = 4 * (v * 2048 + u), dst = 4 * (j * width + i);
        const light = 0.63 + 0.37 * depth + 0.12 * (y - x);
        for (let k = 0; k < 3; k++) data[dst + k] = texture[src + k] * light + 38 * (1 - depth) ** 3;
        data[dst + 3] = 255;
      }
    }
    ctx.putImageData(image, 0, 0);
    // Show the map's center only on the near side of the globe.
    const delta = origin.x - center.x;
    const a = Math.sin(there), b = Math.cos(there) * Math.cos(delta);
    if (a * sin + b * cos > 0) {
      const x = width / 2 + r * Math.cos(there) * Math.sin(delta);
      const y = height / 2 - r * (a * cos - b * sin);
      dot(ctx, x, y, scale);
    }
  }
  function repaint() { if (!frame) frame = requestAnimationFrame(draw); }

  // ---- Zoom. Where a pointer or two fingers are, the ground stays under them; the buttons and keys hold the middle.
  function placeAt(px, py) {
    const dx = px - canvas.clientWidth / 2, dy = canvas.clientHeight / 2 - py;
    if (!onGlobe()) return { x: center.x + dx / size(z), y: center.y + dy / size(z) };
    const a = dx / radius(), b = dy / radius(), c = 1 - a * a - b * b;
    if (c < 0) return null;
    const lat = latOf(center.y), depth = Math.sqrt(c);
    return { x: center.x + Math.atan2(a, depth * Math.cos(lat) - b * Math.sin(lat)),
             y: up(Math.asin(Math.max(-1, Math.min(1, b * Math.cos(lat) + depth * Math.sin(lat)))) / rad) };
  }
  function hold() {
    if (pin) {
      center.x = pin.at.x - (pin.px - canvas.clientWidth / 2) / size(z);
      center.y = pin.at.y - (canvas.clientHeight / 2 - pin.py) / size(z);
    } else if (!moved) center = drift();
    center.x = wrap(center.x);
    center.y = Math.max(-up(85), Math.min(up(85), center.y));
  }
  // Without a pointer: the marked spot stays in the middle near by, and the view widens toward the whole country.
  function drift() {
    const lon = origin.x / rad, lat = latOf(origin.y) / rad, span = spanAt(z);
    if (lon < -126 || lon > -66 || lat < 24 || lat > 50) return { ...origin };
    const amount = Math.min(1, Math.max(0, (span - 18) / 54));
    // Around 116 degrees it swings west, so that Hawaii and the Aleutians are in.
    const west = onGlobe() ? 0 : Math.max(0, 1 - Math.abs(span - 116) / (span < 116 ? 44 : 64));
    const x = (-96 - 26 * west) * rad, y = up(38) + (up(52) - up(38)) * west;
    return { x: origin.x + (x - origin.x) * amount, y: origin.y + (y - origin.y) * amount };
  }
  // One frame on the way to aim. True when the trail map has taken over.
  function step(now) {
    const passed = Math.min(50, last ? now - last : 16);
    if (z !== aim) {
      z = reduced.matches || Math.abs(aim - z) < 0.002 ? aim : z + (aim - z) * (1 - Math.exp(-passed / 75));
      hold();
    }
    if (been && aim >= nearest() && z >= nearest() - 0.01 && back()) return true;
    last = z === aim ? 0 : now;
    if (z !== aim) repaint();
    return false;
  }
  function look(next) {
    const was = globe;
    globe = next;
    past = 0;
    if (globe && document.activeElement === less) moreIn.focus({ preventScroll: true });
    less.disabled = globe;
    dialog.setAttribute('aria-label', globe ? 'Earth overview' : 'Flat map overview');
    canvas.setAttribute('aria-label', 'Drag or use arrow keys to ' + (globe ? 'rotate Earth' : 'pan the map') +
      '. The orange dot marks the map center.');
    if (transition) transition.cancel();
    canvas.style.opacity = globe ? '1' : '0';
    flat.style.opacity = globe ? '0' : '1';
    if (texture && was !== globe && !reduced.matches) {
      // Keep the last frame visible as the other projection fades in.
      transition = (globe ? flat : canvas).animate([{ opacity: 1 }, { opacity: 0 }], { duration: 300, easing: 'ease-in-out' });
    }
    repaint();
  }
  // By this many zoom steps, at a point of the screen or (none given) at the middle.
  function zoomBy(by, px, py, direct) {
    if (!by || leaving) return;
    if (onGlobe()) {
      past = Math.max(0, past + by);
      if (past < 0.35) return;
      const at = px === undefined ? null : placeAt(px, py);
      if (at) moved = true;
      z = aim = farthest();
      look(false);
      pin = at && { at, px, py };
      hold();
      return;
    }
    if (px === undefined) pin = null;
    else if (!direct) {
      pin = { at: placeAt(px, py), px, py };
      moved = true;
    }
    const wish = aim + by, low = farthest();
    aim = Math.max(low, Math.min(nearest(), wish));
    if (aim < nearest()) been = true;
    if (direct) { z = aim; hold(); }
    past = wish < low ? past + low - wish : 0;
    if (past > 0.35) {
      z = aim = low;
      pin = null;
      look(true);
      if (!dragged) center = drift();                 // Earth opens on the country of the marked spot
      center = { x: wrap(center.x), y: center.y };
    }
    repaint();
  }
  function zoom(dir) {
    if (onGlobe()) { zoomBy(dir); return; }
    const span = spanAt(aim), next = dir > 0 ? stops.filter(s => s < span * 0.98).pop() : stops.find(s => s > span * 1.02);
    zoomBy(dir > 0 ? (next ? zoomFor(next) : nearest()) - aim : next ? zoomFor(next) - aim : -1);
  }
  function rotate(dx, dy) {
    if (leaving) return;
    moved = dragged = true;
    pin = null;
    aim = z;
    if (transition) transition.cancel();
    const scale = onGlobe() ? radius() : size(z);
    center.x = wrap(center.x - dx / scale);
    center.y = onGlobe() ? up(latOf(center.y) / rad + dy / scale / rad) : Math.max(-up(85), Math.min(up(85), center.y + dy / scale));
    repaint();
  }
  // The middle of the trail map on this page: in its frame, or beside a panel, that is not the middle of the window.
  function middle() {
    const box = map.getContainer().getBoundingClientRect();
    return [box.left + box.width / 2, box.top + box.height / 2];
  }
  // Zoomed in far enough: the trail map opens where the view is now, not where it was left.
  function back() {
    const at = placeAt(...middle()), spot = { lng: wrap(at.x) / rad, lat: latOf(at.y) / rad };
    if (moved) {
      const region = B.regionAt(spot);
      if (!region) {
        aim = z = nearest() - 0.05;
        pin = null;
        note.textContent = 'No trail map here yet. Zoom out, or go “Back to map”.';
        note.hidden = false;
        clearTimeout(quiet);
        quiet = setTimeout(() => { note.hidden = true; }, 5000);
        return false;
      }
      B.toRegion(spot);
      map.jumpTo({ center: spot, zoom: nearest() });
    }
    leaving = true;
    if (reduced.matches) { dialog.close(); return true; }
    transition = dialog.animate([{ opacity: 1 }, { opacity: 0 }], { duration: 200, easing: 'ease-out', fill: 'forwards' });
    transition.onfinish = () => dialog.close();
    return true;
  }
  function show() {
    if (dialog.open || B.busy || B.measuring || B.stand?.on() || document.documentElement.classList.contains('embed-idle')) return false;
    const pt = map.getCenter(), [mx, my] = middle();
    origin = { x: pt.lng * rad, y: up(pt.lat) };
    center = { ...origin };
    moved = leaving = been = dragged = false;
    pin = null;
    last = 0;
    dialog.showModal();
    z = aim = map.getZoom();
    center.x -= (mx - canvas.clientWidth / 2) / size(z);
    center.y -= (canvas.clientHeight / 2 - my) / size(z);
    globe = false;
    look(false);
    if (!states) fetch('assets/overview-states.json').then(r => r.ok ? r.json() : null).then(data => {
      if (Array.isArray(data)) { states = data; repaint(); }
    }).catch(() => {}); // Older offline copies still have the coastline.
    if (!reduced.matches) dialog.animate([{ opacity: 0 }, { opacity: 1 }], { duration: 220, easing: 'ease-in' });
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
    return true;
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
    if (show()) zoom(-1);
  }, true);
  const root = map.getContainer();
  root.addEventListener('wheel', e => {
    if (e.deltaY <= 0 || !atLimit() || !e.target.closest('.maplibregl-canvas')) return;
    e.preventDefault();
    e.stopPropagation();
    if (show()) roll(e);
  }, { capture: true, passive: false });
  root.addEventListener('keydown', e => {
    if (e.key === '-' && atLimit()) { e.preventDefault(); e.stopPropagation(); if (show()) zoom(-1); }
  }, true);
  const distance = touches => Math.hypot(touches[0].clientX - touches[1].clientX, touches[0].clientY - touches[1].clientY);
  const between = touches => [(touches[0].clientX + touches[1].clientX) / 2, (touches[0].clientY + touches[1].clientY) / 2];
  // Two fingers: the ground between them stays between them. The fingers keep sending to the element they first touched,
  // so one pinch goes on from the trail map into the overview, and from the overview back onto the trail map.
  function squeeze(e) {
    const d = distance(e.touches), [px, py] = between(e.touches), by = Math.log2(d / pinch);
    pinch = d;
    if (handed) {
      map.easeTo({ zoom: map.getZoom() + by, around: map.unproject([px - handed.left, py - handed.top]), duration: 0 });
      return;
    }
    if (leaving) { handed = root.getBoundingClientRect(); return; }
    if (!onGlobe()) {
      if (!pin || !pin.fingers) pin = { at: placeAt(px, py), fingers: true };
      pin.px = px;
      pin.py = py;
      moved = true;
      if (aim === nearest() && by > 0 || z + by >= nearest()) { aim = nearest(); z = aim; hold(); repaint(); return; }
    }
    zoomBy(by, px, py, !onGlobe());
  }
  const released = () => { pinch = 0; handed = null; if (pin && pin.fingers) pin = null; };
  root.addEventListener('touchstart', e => { if (e.touches.length === 2) pinch = distance(e.touches); }, { passive: true });
  root.addEventListener('touchmove', e => {
    if (e.touches.length !== 2 || !pinch) return;
    if (dialog.open || handed) { e.preventDefault(); e.stopPropagation(); squeeze(e); return; }
    if (!atLimit()) { pinch = distance(e.touches); return; }
    if (distance(e.touches) < pinch - 8) {
      e.preventDefault();
      if (show()) squeeze(e);
    }
  }, { capture: true, passive: false });
  // Heard at the window, wherever the fingers began: a pinch that never ends would hold on to every later touch
  ['touchend', 'touchcancel'].forEach(n => window.addEventListener(n, released, { capture: true, passive: true }));
  window.addEventListener('blur', released);
  // A mouse wheel sends few big numbers, a touchpad many small ones, and a pinch on a touchpad still smaller ones with ctrlKey.
  function roll(e) {
    const by = e.deltaMode ? e.deltaY * 30 : e.deltaY;
    zoomBy(-Math.max(-120, Math.min(120, by)) * (e.ctrlKey ? 0.012 : 0.0045), e.clientX, e.clientY);
  }
  dialog.addEventListener('wheel', e => {
    e.preventDefault();
    // The trail map has taken over and only the fading picture is still above it
    if (leaving) map.getCanvas().dispatchEvent(new WheelEvent('wheel', e));
    else if (e.deltaY) roll(e);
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
    const dx = e.clientX - drag.clientX, dy = e.clientY - drag.clientY;
    if (!dx && !dy) return;
    rotate(dx, dy);
    drag = e;
  });
  canvas.addEventListener('lostpointercapture', () => { drag = null; });
  canvas.addEventListener('dblclick', e => zoomBy(e.shiftKey ? -1 : 1, e.clientX, e.clientY));
  canvas.addEventListener('touchstart', e => { if (e.touches.length === 2) { pinch = distance(e.touches); aim = z; pin = null; } });
  canvas.addEventListener('touchmove', e => {
    if (e.touches.length !== 2 || !pinch) return;
    e.preventDefault();
    squeeze(e);
  }, { passive: false });
  ['touchend', 'touchcancel'].forEach(n => canvas.addEventListener(n, () => { drag = null; }));
  dialog.addEventListener('close', () => {
    drag = null;
    // Fingers still on the glass after the trail map took over go on with it
    note.hidden = true;
    handed = leaving && pinch ? root.getBoundingClientRect() : null;
    if (!handed) pinch = 0;
    pin = null;
    leaving = false;
    if (transition) { transition.onfinish = null; transition.cancel(); transition = null; }
    flat.width = canvas.width = 0;
    flat.height = canvas.height = 0;
  });
  window.addEventListener('resize', () => { if (dialog.open && !onGlobe()) aim = z = Math.max(farthest(), Math.min(nearest(), aim)); repaint(); });
})();
