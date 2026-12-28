// A temporary, noninteractive view of the verified Granite road preview.
// Match the default MapLibre camera, which uses 512 px tiles at zoom 13.
(function () {
  'use strict';
  var canvas, map, timer, ended = false;
  var center = [-118.4175, 44.8097], zoom = 13, world = 512 * Math.pow(2, zoom);

  function remove() {
    ended = true;
    clearTimeout(timer);
    if (canvas) canvas.remove();
    if (map) {
      map.off('render', check);
      map.off('move', moved);
    }
    window.removeEventListener('resize', remove);
    window.removeEventListener('pagehide', remove);
    window.removeEventListener('offline', remove);
    document.removeEventListener('pointerdown', remove, true);
    document.removeEventListener('keydown', remove, true);
    document.removeEventListener('wheel', remove, true);
  }

  function moved() {
    var at = map.getCenter();
    if (Math.abs(at.lng - center[0]) > 0.000001 || Math.abs(at.lat - center[1]) > 0.000001 ||
        map.getZoom() !== zoom || map.getBearing() || map.getPitch()) remove();
  }

  function check() {
    if (!map.getLayer('roads-solid')) return;
    var layers = ['roads-solid', 'roads-main', 'roads-dash'];
    if (map.queryRenderedFeatures({ layers: layers }).length) remove();
  }

  function y(lat) {
    return Math.asinh(Math.tan(lat * Math.PI / 180)) * world / (2 * Math.PI);
  }

  function paint(data) {
    if (!data || ended || !document.getElementById('map') || !window.LEGEND || performance.now() >= 10000) return;
    var width = window.innerWidth, height = window.innerHeight, ratio = Math.min(2, window.devicePixelRatio || 1);
    var paths = {}, offset = y(center[1]);
    data.features.forEach(function (feature) {
      var kind = feature.properties.kind, line = feature.geometry;
      if (line.type !== 'LineString' || !['main', 'open', 'other', 'closed', 'unclear'].includes(kind)) return;
      var path = paths[kind] || (paths[kind] = new Path2D());
      line.coordinates.forEach(function (point, i) {
        var x = width / 2 + (point[0] - center[0]) * world / 360;
        var v = height / 2 + offset - y(point[1]);
        if (i) path.lineTo(x, v); else path.moveTo(x, v);
      });
    });
    canvas = document.createElement('canvas');
    canvas.id = 'first-paint';
    canvas.setAttribute('aria-hidden', 'true');
    canvas.style.cssText = 'position:fixed;inset:0;width:100%;height:100%;pointer-events:none;z-index:1';
    canvas.width = Math.round(width * ratio);
    canvas.height = Math.round(height * ratio);
    var ctx = canvas.getContext('2d');
    if (!ctx) return;
    ctx.scale(ratio, ratio);
    ctx.lineJoin = ctx.lineCap = 'round';
    ['open', 'other', 'main', 'closed', 'unclear'].forEach(function (kind) {
      if (!paths[kind]) return;
      var key = 'road' + kind[0].toUpperCase() + kind.slice(1), road = window.LEGEND[key];
      var size = kind === 'main' ? 2.8 + 2.2 / 3 : 1.2 + 1.4 / 3;
      ctx.setLineDash([]);
      ctx.strokeStyle = '#2b2118';
      ctx.globalAlpha = kind === 'main' ? 0.8 : 0.7;
      ctx.lineWidth = size + (kind === 'main' ? 2 : 1.6);
      ctx.stroke(paths[kind]);
      ctx.globalAlpha = 1;
      ctx.strokeStyle = road.color;
      ctx.lineWidth = size;
      if (road.dash) ctx.setLineDash([3 * size, 1.5 * size]);
      ctx.stroke(paths[kind]);
    });
    if (!ended) (map ? map.getContainer() : document.body).appendChild(canvas);
  }

  window.firstPaint = function (preview) {
    if (ended || timer) return;
    try {
      if (navigator.onLine === false || location.hash || window.self !== window.top ||
          localStorage.getItem('layer:roads') === '0' || localStorage.getItem('base') === 'sat' ||
          ['markers', 'truck', 'trip-now', 'wayback'].some(function (key) { return localStorage.getItem(key); }) ||
          ['Main', 'Open', 'Other', 'Closed', 'Unclear'].some(function (key) { return localStorage.getItem('part:road' + key) === '0'; })) return;
    } catch (e) { return; }
    if (performance.now() >= 10000) return;
    timer = setTimeout(remove, 10000 - performance.now());
    window.addEventListener('resize', remove);
    window.addEventListener('pagehide', remove);
    window.addEventListener('offline', remove);
    document.addEventListener('pointerdown', remove, true);
    document.addEventListener('keydown', remove, true);
    document.addEventListener('wheel', remove, true);
    preview.then(paint).catch(remove);
  };
  window.firstPaint.attach = function (instance) {
    if (ended || !timer) return;
    map = instance;
    if (canvas) map.getContainer().appendChild(canvas);
    map.on('render', check);
    map.on('move', moved);
    moved();
  };
  window.firstPaint.center = center;
}());
