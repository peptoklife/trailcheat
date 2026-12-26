/* Trailcheat: where the big files are (3D ski maps, and the layer files of areas that have moved there). THE ONE PLACE that says it:
   pages and offline workers all read this file. Change it with `python3 tools/storage.py --at <address>`, which also changes the
   security rules in vercel.json and renews the ski maps' workers. Files there never change under the same name. */
'use strict';
self.STORAGE = 'https://files.trailcheat.com/';
// The address of one layer file. An area that has moved says so in layers/areas.json: "from": "layers/<area>/<version>/".
self.layerFile = function (area, name) {
  return (area.from ? self.STORAGE + area.from : 'layers/' + area.id + '/') + name + '.json';
};
