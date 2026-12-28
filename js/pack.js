/* Sidecars from tools/pack_layers.py. Leave time for the map between batches. */
'use strict';
(function () {
  var depth = { Point: 0, LineString: 1, MultiPoint: 1, Polygon: 2, MultiLineString: 2, MultiPolygon: 3 };

  function check(ok) {
    if (!ok) throw new Error('Bad packed layer');
  }

  function parse(text, name, digest) {
    return new Promise(function (resolve, reject) {
      var worker = new Worker('js/pack-worker.js');
      var timer = setTimeout(fail, 30000);
      function finish() {
        clearTimeout(timer);
        worker.terminate();
      }
      function fail() {
        finish();
        reject(new Error('Bad packed layer'));
      }
      worker.onerror = worker.onmessageerror = fail;
      worker.onmessage = function (event) {
        if (!event.data) return fail();
        finish();
        resolve(event.data);
      };
      worker.postMessage([text, name, digest]);
    });
  }

  function decode(data) {
    var scale = data[2], origin = data[3], keys = data[4], values = data[5], rows = data[6];
    var precise = origin[0] || origin[1], exponent = 'e-' + (String(scale).length - 1);

    function number(offset, axis) {
      // Add the origin exactly before rounding the decimal to a double.
      return Number(String(BigInt(origin[axis]) * BigInt(scale) + BigInt(offset)) + exponent);
    }

    function points(coords, level) {
      check(Array.isArray(coords));
      if (level > 1) return coords.map(function (part) { return points(part, level - 1); });
      check(level === 0 ? coords.length === 2 : coords.length % 2 === 0);
      var x = 0, y = 0, out = [];
      for (var i = 0; i < coords.length; i += 2) {
        x += coords[i];
        y += coords[i + 1];
        out.push(precise ? [number(x, 0), number(y, 1)] : [x / scale, y / scale]);
      }
      return level ? out : out[0];
    }

    function feature(row) {
      var props = row[0], kind = row[1], properties = {};
      check(Array.isArray(props) && props.length % 2 === 0 && typeof depth[kind] === 'number');
      for (var i = 0; i < props.length; i += 2) {
        var key = keys[props[i]], value = values[props[i + 1]];
        check(typeof key === 'string' && value !== undefined);
        if (key === '__proto__') Object.defineProperty(properties, key, { value: value, enumerable: true, writable: true, configurable: true });
        else properties[key] = value;
      }
      return { type: 'Feature', properties: properties, geometry: { type: kind, coordinates: points(row[2], depth[kind]) } };
    }

    return new Promise(function (resolve, reject) {
      var i = 0;
      function batch() {
        try {
          var until = performance.now() + 6;
          while (i < rows.length) {
            rows[i] = feature(rows[i]);
            if (++i % 32 === 0 && performance.now() >= until) break;
          }
          if (i < rows.length) setTimeout(batch, 0);
          else resolve({ type: 'FeatureCollection', features: rows });
        } catch (e) { reject(e); }
      }
      batch();
    });
  }
  // The short startup preview can reuse the worker's validator without waiting
  // for a worker request behind the map library. Full layers still use workers.
  self.unpackPreview = function (text, name, digest) {
    return decode(validatePack(text, name, digest));
  };
  self.unpackLayer = function (text, name, digest) {
    return parse(text, name, digest).then(decode);
  };
}());
